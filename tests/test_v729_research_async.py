#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.29: 策略研究异步化 —— 等权组合 / 任务接口 / 子进程执行器

覆盖:
- 等权组合 (归一化后逐点平均) 与空曲线诚实降级
- JSON 安全序列化 (NaN/Inf → None, 前端 JSON.parse 不炸)
- 研究任务类型注册到 jobs 队列
- 重研究路由已改为线程池执行 (源码级门禁: 回测阻塞事件循环的回归防线)
- 任务接口: 类型校验 / 结果文件回读 / 运行中不返回结果 / 取消 404
"""
import asyncio
import json
import os

import pytest


def _run(coro):
    return asyncio.run(coro)


def _backend(*parts):
    base = os.path.join(os.path.dirname(__file__), '..', 'backend')
    return os.path.join(base, *parts)


# ─── 等权组合 ─────────────────────────────────────

def test_equal_weight_portfolio_combines_curves():
    from research_worker import equal_weight_portfolio
    items = [
        {'strategy_id': 'a', 'name': 'A', 'ok': True,
         'result': {'equity_curve_index': [1.0, 1.1, 1.2],
                    'equity_dates': ['20261126', '20261127', '20261128']}},
        {'strategy_id': 'b', 'name': 'B', 'ok': True,
         'result': {'equity_curve_index': [1.0, 0.9, 1.0],
                    'equity_dates': ['20261126', '20261127', '20261128']}},
        {'strategy_id': 'bad', 'ok': False, 'result': {}},
    ]
    p = equal_weight_portfolio(items, initial_capital=1000000)
    assert p['ok'] is True
    assert [m['strategy_id'] for m in p['members']] == ['a', 'b']
    idx = p['equity_curve_index']
    assert idx[0] == pytest.approx(1.0)
    assert idx[1] == pytest.approx(1.0)
    assert idx[2] == pytest.approx(1.1)
    assert p['metrics']['total_return'] == pytest.approx(10.0)
    assert p['metrics']['annual_return'] is None, "样本不足 18 个月不得输出年化"
    assert p['metrics']['final_equity'] == pytest.approx(1100000.0)
    assert p['equity_curve'][-1]['date'] == '20261128'
    assert p['equity_curve'][-1]['value'] == pytest.approx(1100000.0)


def test_equal_weight_portfolio_without_curves_is_honest():
    from research_worker import equal_weight_portfolio
    p = equal_weight_portfolio([{'strategy_id': 'x', 'ok': False}])
    assert p['ok'] is False and p['equity_curve'] == [] and p['metrics'] == {}


def test_json_safe_strips_nan_and_inf():
    from research_worker import _json_safe
    assert _json_safe(float('nan')) is None
    assert _json_safe(float('inf')) is None
    assert _json_safe({'a': float('nan'), 'b': [1, 2]}) == {'a': None, 'b': [1, 2]}


# ─── 任务注册 / 路由非阻塞门禁 ──────────────────────

def test_research_task_types_registered():
    import jobs
    import research_jobs
    for task_type in research_jobs.KIND_TASK_TYPE.values():
        assert task_type in jobs._registry, '%s 未注册到任务队列' % task_type


def test_heavy_research_routes_are_threaded():
    """回测/扫描/因子重接口必须走线程池 —— 防止再次阻塞唯一事件循环"""
    src = open(_backend('api', 'v1', 'strategy_research.py'), encoding='utf-8').read()
    assert src.count('asyncio.to_thread') >= 5, '回测/扫描/因子接口应全部下沉线程池'
    assert 'run_backtest_impl' in src and 'run_sweep_impl' in src


def test_worker_rejects_unknown_kind():
    from research_worker import dispatch
    with pytest.raises(ValueError):
        dispatch('nope', {}, lambda p, m='': None)


def test_research_task_routes_are_registered_under_strategies():
    """部署冒烟回归: 子路由若再带 /strategies 前缀, 实际路径会变成
    /api/strategies/strategies/research-tasks (v7.29 首次部署踩中)。

    fastapi 0.141+ 的 include_router 会产生 _IncludedRouter 包装(无 .path,
    不暴露子路由), 遍历 router.routes 不可靠 — 改用生产 app 的 OpenAPI 校验。
    """
    from main_new import app as _app
    paths = set(_app.openapi().get('paths', {}).keys())
    for p in ('/api/strategies/research-tasks',
              '/api/strategies/research-tasks/{job_id}',
              '/api/strategies/research-tasks/{job_id}/cancel'):
        assert p in paths, f'生产路由缺失 {p}'
    assert not [p for p in paths if p.startswith('/api/strategies/strategies')], '子路由前缀与父路由重复'


# ─── 任务接口 ─────────────────────────────────────

def test_create_task_rejects_unknown_kind():
    from fastapi import HTTPException
    from api.v1 import strategy_research_tasks as t
    with pytest.raises(HTTPException) as ei:
        _run(t.create_research_task({'kind': 'nope'}, {}))
    assert ei.value.status_code == 400


def test_create_task_returns_job_id(monkeypatch):
    import research_jobs
    from api.v1 import strategy_research_tasks as t
    monkeypatch.setattr(research_jobs, 'submit', lambda kind, payload: 'J-TEST')
    out = _run(t.create_research_task({'kind': 'backtest_batch', 'strategy_ids': ['a']}, {}))
    assert out['job_id'] == 'J-TEST'
    assert out['kind'] == 'backtest_batch'
    assert out['task_type'] == 'research_backtest_batch'


def test_task_status_reads_result_file(monkeypatch, tmp_path):
    import jobs
    from api.v1 import strategy_research_tasks as t
    rf = tmp_path / 'r.json'
    rf.write_text(json.dumps({'ok': True, 'data': {
        'items': [{'strategy_id': 'a'}], 'summary': [{'strategy_id': 'a'}]}}), encoding='utf-8')
    fake = {'job_id': 'J1', 'task_type': 'research_backtest_batch', 'status': 'success',
            'progress': 100, 'message': '完成', 'error': None,
            'result': {'kind': 'backtest_batch', 'data_file': str(rf),
                       'summary': [{'strategy_id': 'a'}]}}
    monkeypatch.setattr(jobs, 'get_task', lambda jid: fake)
    out = _run(t.get_research_task('J1', {}))
    assert out['status'] == 'success'
    assert out['result']['items'][0]['strategy_id'] == 'a'
    assert out['summary'] == [{'strategy_id': 'a'}]


def test_task_status_running_has_no_result(monkeypatch):
    import jobs
    from api.v1 import strategy_research_tasks as t
    fake = {'job_id': 'J2', 'task_type': 'research_sweep', 'status': 'running',
            'progress': 30, 'message': '扫描中', 'error': None}
    monkeypatch.setattr(jobs, 'get_task', lambda jid: fake)
    out = _run(t.get_research_task('J2', {}))
    assert out['status'] == 'running'
    assert 'result' not in out


def test_cancel_unknown_job_404(monkeypatch):
    import jobs
    from fastapi import HTTPException
    from api.v1 import strategy_research_tasks as t
    monkeypatch.setattr(jobs, 'get_task', lambda jid: None)
    with pytest.raises(HTTPException) as ei:
        _run(t.cancel_research_task('nope', {}))
    assert ei.value.status_code == 404
