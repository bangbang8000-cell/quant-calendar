# -*- coding: utf-8 -*-
"""v7.27-fix: Fuyao 配置页状态误报「关闭」回归测试

根因（生产实测）:
  1. `/api/market/datasource/test/fuyao` 落入通用分支且无 fuyao 分支 → 返回 None，
     前端 data.success 为 undefined → 判为连接失败/未启用;
  2. 后端 GET /datasource/config 已返回 fuyao 段（掩码），但前端 datasourceConfig
     只维护三源 → 统一表 fuyao 行开关恒为 false（显示关闭），编辑抽屉也打不开。
"""
import os

import pytest

from data_sources._manager import DataSourceManager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture()
def manager(monkeypatch):
    """隔离实例：注入 Key，避免复用真实单例与 .env 状态。"""
    monkeypatch.setenv('FUYAO_API_KEY', 'sk-fuyao-test-key-123456')
    old = DataSourceManager._instance
    DataSourceManager._instance = None
    mgr = DataSourceManager()
    yield mgr
    DataSourceManager._instance = old


class _FakeFuyaoClient:
    def __init__(self, result):
        self.result = result
        self.pings = 0

    def ping(self):
        self.pings += 1
        return self.result


def test_test_connection_fuyao_ok(manager):
    """ping 成功 → success=True 并带延迟，前端展示「已连接」。"""
    client = _FakeFuyaoClient({'ok': True, 'latency_ms': 23, 'reason': None, 'detail': ''})
    manager._clients['fuyao'] = client
    r = manager.test_connection('fuyao')
    assert r['success'] is True
    assert '连接成功' in r['message'] and '23ms' in r['message']
    assert client.pings == 1


def test_test_connection_fuyao_failure(manager):
    """ping 失败 → success=False，消息带 reason/detail，不再返回 None。"""
    manager._clients['fuyao'] = _FakeFuyaoClient(
        {'ok': False, 'latency_ms': 5, 'reason': 'network', 'detail': 'timeout'})
    r = manager.test_connection('fuyao')
    assert r['success'] is False
    assert 'network' in r['message'] and 'timeout' in r['message']


def test_test_connection_fuyao_not_configured(manager):
    """无 Key（客户端未建立）→ 明确提示环境变量，而非「未初始化」。"""
    manager._clients.pop('fuyao', None)
    r = manager.test_connection('fuyao')
    assert r['success'] is False
    assert 'FUYAO_API_KEY' in r['message']


def test_test_connection_fuyao_disabled(manager):
    """配置层禁用优先于客户端存在。"""
    manager.config['sources']['fuyao']['enabled'] = False
    r = manager.test_connection('fuyao')
    assert r['success'] is False and '已禁用' in r['message']


def test_fuyao_capabilities_snapshot_ready(manager):
    """客户端就绪 + 默认配置 → 能力矩阵为 True（供统一表/状态接口使用）。"""
    manager._clients['fuyao'] = _FakeFuyaoClient({'ok': True})
    caps = manager.fuyao_capabilities_snapshot()
    assert caps['news'] is True and caps['special'] is True


def test_frontend_datasource_config_includes_fuyao():
    """前端必须初始化并合并 fuyao，否则统一表开关恒为关闭。"""
    src = open(os.path.join(ROOT, 'frontend', 'js', 'system.js'), encoding='utf-8').read()
    assert 'fuyao: { enabled: true' in src, 'datasourceConfig 缺少 fuyao 默认项'
    assert "fuyao: decorate('fuyao')" in src, 'loadDatasourceConfig 未合并后端 fuyao 段'
    assert 'merged.enabled === undefined' in src, '缺省 enabled 需视为启用'


def test_frontend_fuyao_drawer_reads_key_from_env():
    """编辑抽屉对 fuyao 只提示环境变量，不提供可写 Token 输入。"""
    part2 = open(os.path.join(ROOT, 'frontend', 'js', 'components', 'system', 'view-part2.js'),
                 encoding='utf-8').read()
    assert "dsDrawerKey === 'fuyao'" in part2
    assert 'FUYAO_API_KEY' in part2
