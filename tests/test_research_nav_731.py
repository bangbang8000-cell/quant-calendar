# -*- coding: utf-8 -*-
"""v7.31 FR-C1：研究域成员 6 个 + 回测记录唯一入口（7.28.2 已达成，此处锁定）。

覆盖 TC-C1-01~03 的静态/结构部分。
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _nav():
    code = ("const n=require('./frontend/js/nav-merge-core.js');"
            "const r=n.nav().find(x=>x.key==='research');"
            "console.log(JSON.stringify({count:r.members.length,"
            "keys:r.members.map(m=>m.key)}));")
    out = subprocess.run(['node', '-e', code], cwd=str(ROOT),
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_tc_c1_01_six_members():
    nav = _nav()
    assert nav['count'] == 6
    assert nav['keys'] == [
        'research-overview', 'quant-research', 'strategy-workbench',
        'research-history', 'pattern-lab', 'marketplace',
    ]


def test_tc_c1_02_backtest_history_not_member():
    src = (ROOT / 'frontend/js/nav-merge-core.js').read_text(encoding='utf-8')
    assert "{ key: 'backtest-history'" not in src
    assert 'backtest-history' in src  # 仅作为 LEGACY_SUB 重定向存在
