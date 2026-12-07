# -*- coding: utf-8 -*-
"""v7.31 FR-C5：官方策略种子幂等发布。

覆盖 TC-C5-01~02 的后端逻辑部分；DB 级幂等由 publish_item 的
(kind, ref_id, version) 唯一语义保证。
"""
import marketplace


def test_tc_c5_02_seed_passes_official_actor(monkeypatch):
    calls = []

    def fake_publish(**kwargs):
        calls.append(kwargs)
        return {'id': 'item_1'}

    monkeypatch.setattr(marketplace, 'publish_item', fake_publish)
    out = marketplace.seed_official_items([
        {'kind': 'strategy', 'ref_id': 'multi_factor', 'title': '多因子'},
    ])
    assert out['ok'] == 1 and out['failed'] == 0
    assert calls[0]['actor'] == 'official'
    assert calls[0]['ref_id'] == 'multi_factor'
    assert calls[0]['version'] == '1.0.0'


def test_tc_c5_02_single_failure_not_blocking(monkeypatch):
    def fake_publish(**kwargs):
        if kwargs['ref_id'] == 'bad':
            raise marketplace.MarketError('boom')
        return {'id': 'ok'}

    monkeypatch.setattr(marketplace, 'publish_item', fake_publish)
    out = marketplace.seed_official_items([
        {'kind': 'strategy', 'ref_id': 'good'},
        {'kind': 'strategy', 'ref_id': 'bad'},
    ])
    assert out['attempted'] == 2
    assert out['ok'] == 1 and out['failed'] == 1
    assert any(not r['ok'] for r in out['items'])


def test_tc_c5_02_empty_seed_is_noop(monkeypatch):
    called = []
    monkeypatch.setattr(marketplace, 'publish_item',
                        lambda **kw: called.append(kw) or {'id': 'x'})
    out = marketplace.seed_official_items([])
    assert out['attempted'] == 0
    assert called == []
