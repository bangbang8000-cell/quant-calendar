#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.29: 策略研究 — 异步任务接口 (提交/轮询/取消)

前端不再同步调用回测/扫描/因子重接口 (那会把整页卡住), 改为:
  POST /api/strategies/research-tasks  {kind, ...} → {job_id}
  GET  /api/strategies/research-tasks/{job_id}      → 状态/进度/结果
  POST /api/strategies/research-tasks/{job_id}/cancel

重计算在独立子进程执行 (research_worker.py), 结果从结果文件读出,
jobs.json 只保留摘要, 避免大净值曲线让任务表膨胀。
"""
import json
import os
from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException

import jobs
import research_jobs
from auth import get_non_guest_user

# 注意: 本路由被 include 进后端已有的 /strategies 路由, 这里不能再带 prefix,
# 否则实际路径会变成 /api/strategies/strategies/research-tasks (v7.29 部署冒烟发现)。
router = APIRouter(tags=['策略研究'])


@router.post('/research-tasks')
async def create_research_task(body: Dict[str, Any],
                               _: Dict = Depends(get_non_guest_user)):
    """提交研究任务 (立即返回 job_id, 前端轮询进度)"""
    body = body or {}
    kind = body.get('kind') or ''
    if kind not in research_jobs.KIND_TASK_TYPE:
        raise HTTPException(status_code=400, detail='不支持的研究任务类型: %s' % kind)
    payload = {k: v for k, v in body.items() if k != 'kind'}
    try:
        job_id = research_jobs.submit(kind, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {'job_id': job_id, 'kind': kind,
            'task_type': research_jobs.KIND_TASK_TYPE[kind]}


@router.get('/research-tasks/{job_id}')
async def get_research_task(job_id: str, _: Dict = Depends(get_non_guest_user)):
    """查询任务状态; 成功时附带完整结果 (从结果文件读取)"""
    j = jobs.get_task(job_id)
    if not j:
        raise HTTPException(status_code=404, detail='任务不存在')
    resp = {
        'job_id': job_id,
        'kind': research_jobs.TASK_TYPE_KIND.get(j.get('task_type'), ''),
        'status': j.get('status'),
        'progress': j.get('progress', 0),
        'message': j.get('message') or '',
        'error': j.get('error'),
    }
    extra = j.get('result') or {}
    if j.get('status') == 'success' and isinstance(extra, dict):
        resp['summary'] = extra.get('summary')
        path = extra.get('data_file')
        if path and os.path.isfile(path):
            try:
                with open(path, encoding='utf-8') as f:
                    resp['result'] = (json.load(f) or {}).get('data')
            except Exception:  # noqa: BLE001 — 结果文件损坏时如实返回空
                resp['result'] = None
    return resp


@router.post('/research-tasks/{job_id}/cancel')
async def cancel_research_task(job_id: str, _: Dict = Depends(get_non_guest_user)):
    """取消任务 (运行中将终止独立子进程)"""
    if jobs.get_task(job_id) is None:
        raise HTTPException(status_code=404, detail='任务不存在')
    jobs.cancel_task(job_id)
    return {'success': True, 'job_id': job_id}
