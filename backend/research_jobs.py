#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.29: 策略研究任务 — 任务队列接入 + 独立子进程执行 (research_jobs.py)

设计:
- 复用 backend/jobs.py 的持久化任务队列 (提交/进度/暂停/取消/重试), 不另起一套
- 真正的重计算交给独立解释器进程 (research_worker.py), 与 Web 进程隔离:
  回测期间 /api/health、菜单、WS 不再被占住; 取消 = terminate 子进程
- 进度/结果经 data/research_jobs/{job_id}.* 文件回传, jobs.json 只存摘要,
  避免大结果 (净值曲线/交易明细) 把任务表撑爆
"""
import json
import logging
import os
import subprocess
import sys
import time

import jobs
import paths

logger = logging.getLogger(__name__)

_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
_WORKER = os.path.join(_BACKEND_DIR, 'research_worker.py')
TASK_DIR = os.path.join(paths.DATA_DIR, 'research_jobs')

KIND_TASK_TYPE = {
    'backtest': 'research_backtest',
    'backtest_batch': 'research_backtest_batch',
    'sweep': 'research_sweep',
    'factor_ic': 'research_factor_ic',
    'factor_detail': 'research_factor_detail',
    'factor_layer': 'research_factor_layer',
    'custom_backtest': 'research_custom_backtest',
}
TASK_TYPE_KIND = {v: k for k, v in KIND_TASK_TYPE.items()}

_CREATE_NO_WINDOW = 0x08000000 if os.name == 'nt' else 0


def _ensure_dir():
    if not os.path.isdir(TASK_DIR):
        os.makedirs(TASK_DIR, exist_ok=True)


def _read_json(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception:  # noqa: BLE001 — 文件不存在/半写均视为无数据
        return None


def _terminate(proc):
    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception as e:  # noqa: BLE001 — 正常退出报错时降级为 kill
        logger.debug('terminate 失败, 降级 kill: %s', e)
        try:
            proc.kill()
        except Exception as e2:  # noqa: BLE001 — 子进程可能已退出
            logger.debug('kill 失败(子进程可能已退出): %s', e2)


def submit(kind, payload=None):
    """提交研究任务 → job_id (立即返回, worker 线程随后拉起子进程)"""
    if kind not in KIND_TASK_TYPE:
        raise ValueError('不支持的研究任务类型: %s' % kind)
    body = dict(payload or {})
    body['kind'] = kind
    return jobs.create_task(KIND_TASK_TYPE[kind], body)


def run_research_task(kind, payload, ctx):
    """执行一次研究任务 (由 jobs worker 线程调用)"""
    job_id = ctx.task_id
    _ensure_dir()
    payload_path = os.path.join(TASK_DIR, job_id + '.payload.json')
    progress_path = os.path.join(TASK_DIR, job_id + '.progress.json')
    result_path = os.path.join(TASK_DIR, job_id + '.result.json')
    log_path = os.path.join(TASK_DIR, job_id + '.log')
    for p in (progress_path, result_path):
        try:
            os.remove(p)
        except OSError as e:  # noqa: BLE001 — 首次运行时文件本就不存在
            logger.debug('清理旧任务文件失败(忽略): %s', e)
    with open(payload_path, 'w', encoding='utf-8') as f:
        json.dump(dict(payload or {}), f, ensure_ascii=False)

    env = dict(os.environ)
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONPATH'] = _BACKEND_DIR + os.pathsep + env.get('PYTHONPATH', '')
    ctx.progress(1, '已提交, 正在启动独立计算进程')

    with open(log_path, 'wb') as log:
        proc = subprocess.Popen(
            [sys.executable, _WORKER, payload_path, progress_path, result_path],
            cwd=_BACKEND_DIR, stdout=log, stderr=subprocess.STDOUT,
            env=env, creationflags=_CREATE_NO_WINDOW,
        )
        try:
            last_pct = -1
            while proc.poll() is None:
                if ctx.check_cancelled():
                    _terminate(proc)
                    raise jobs.JobCancelled()
                snap = _read_json(progress_path)
                if isinstance(snap, dict):
                    pct = snap.get('progress')
                    if pct is not None and pct != last_pct:
                        last_pct = int(pct)
                        ctx.progress(last_pct, snap.get('message') or '研究任务执行中')
                time.sleep(0.3)
        finally:
            if proc.poll() is None:
                _terminate(proc)

    data = _read_json(result_path)
    if not isinstance(data, dict):
        raise RuntimeError('研究子进程未产出结果 (退出码 %s, 详见 %s)'
                           % (proc.returncode, os.path.basename(log_path)))
    if not data.get('ok'):
        raise RuntimeError(data.get('error') or '研究任务失败')
    full = data.get('data') or {}
    return {
        'kind': kind,
        'data_file': result_path,
        'summary': full.get('summary') if isinstance(full, dict) else None,
    }


def _runner(kind):
    def _run(payload, ctx):
        return run_research_task(kind, payload, ctx)
    return _run


for _kind, _task_type in KIND_TASK_TYPE.items():
    jobs.register(_task_type)(_runner(_kind))
