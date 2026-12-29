# -*- coding: utf-8 -*-
"""v7.58 组合实时派生对拍: 前端 portfolio-derive.js vs 后端 portfolio.py (TC-759-F07)。

后端 `_position_view` / `_build_summary` 与前端 `derivePosition` / `summarize`
必须逐字段一致（四舍五入 2 位），覆盖 8 组边界样本。
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNNER = os.path.join(BASE, "tests", "portfolio_derive_runner.js")

FIELDS = ('stock_code', 'cost_price', 'quantity', 'close', 'pct_chg',
          'market_value', 'float_profit', 'float_profit_pct', 'day_profit',
          'data_available')
SUMMARY_FIELDS = ('total_cost', 'total_market_value', 'float_profit',
                  'float_profit_pct', 'day_profit', 'day_profit_pct',
                  'cumulative_profit', 'data_available', 'note')


def _pos(code, cost, qty):
    return {'stock_code': code, 'stock_name': code, 'cost_price': cost, 'quantity': qty,
            'created_at': '2026-12-01', 'updated_at': '2026-12-01'}


def _conv(q):
    return None if q is None else {'price': q.get('close'), 'change_pct': q.get('pct_chg')}


def _node(positions, quote, quotes=None):
    qmap = None if quotes is None else {k: _conv(v) for k, v in quotes.items()}
    payload = json.dumps({'positions': positions, 'quote': _conv(quote), 'quotes': qmap})
    proc = subprocess.run(["node", RUNNER], input=payload, capture_output=True,
                          text=True, timeout=30, cwd=BASE)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def _backend(positions, quote):
    from api.v1 import portfolio as pf
    orig = pf._get_quote
    pf._get_quote = lambda code: quote
    try:
        views = [pf._position_view(dict(p)) for p in positions]
        summary = pf._build_summary(views)
    finally:
        pf._get_quote = orig
    return views, summary


def _eq(a, b, where):
    if isinstance(a, float) or isinstance(b, float):
        assert abs(float(a) - float(b)) <= 0.011, f'{where}: {a} != {b}'
    else:
        assert a == b, f'{where}: {a!r} != {b!r}'


def _check(positions, quote, label):
    js = _node(positions, quote)
    views, summary = _backend(positions, quote)
    for i, (jv, bv) in enumerate(zip(js['views'], views)):
        for f in FIELDS:
            _eq(jv.get(f), bv.get(f), f'{label} pos[{i}].{f}')
    for f in SUMMARY_FIELDS:
        _eq(js['summary'].get(f), summary.get(f), f'{label} summary.{f}')


SAMPLES = [
    ("normal", [_pos('A.SH', 10.0, 1000)], {'close': 11.0, 'pct_chg': 2.5}),
    ("pct_null", [_pos('A.SH', 10.0, 1000)], {'close': 11.0, 'pct_chg': None}),
    ("pct_-100", [_pos('A.SH', 10.0, 1000)], {'close': 10.0, 'pct_chg': -100}),
    ("cost_zero", [_pos('A.SH', 0, 1000)], {'close': 5.0, 'pct_chg': 1.0}),
    ("no_quote", [_pos('A.SH', 10.0, 1000)], None),
    ("partial_multi", [_pos('A.SH', 10.0, 1000), _pos('B.SZ', 20.0, 500)], {'close': 21.0, 'pct_chg': -3.2}),
    ("empty", [], None),
    ("neg_profit", [_pos('A.SH', 30.0, 200), _pos('B.SZ', 5.0, 1000)], {'close': 25.0, 'pct_chg': 4.75}),
]


def test_portfolio_derive_matches_backend():
    for label, positions, quote in SAMPLES:
        _check(positions, quote, label)


def test_portfolio_derive_partial_missing_quotes():
    """部分持仓无报价: 有报价者走实时, 缺报价者标 data_available=false, 汇总 note 正确"""
    from api.v1 import portfolio as pf
    positions = [_pos('A.SH', 10.0, 1000), _pos('C.SH', 5.0, 100)]
    qmap = {'A.SH': {'close': 11.0, 'pct_chg': 2.5}, 'C.SH': None}
    orig = pf._get_quote
    pf._get_quote = lambda code: qmap.get(code)
    try:
        views = [pf._position_view(dict(p)) for p in positions]
        summary = pf._build_summary(views)
    finally:
        pf._get_quote = orig
    js = _node(positions, None, quotes={'A.SH': {'close': 11.0, 'pct_chg': 2.5}, 'C.SH': None})
    for i, (jv, bv) in enumerate(zip(js['views'], views)):
        for f in FIELDS:
            _eq(jv.get(f), bv.get(f), f'partial pos[{i}].{f}')
    for f in SUMMARY_FIELDS:
        _eq(js['summary'].get(f), summary.get(f), f'partial summary.{f}')
    assert summary['data_available'] is False and summary['note'] == '部分数据暂不可用'
