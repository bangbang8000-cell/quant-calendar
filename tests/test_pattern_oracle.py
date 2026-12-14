#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""形态口径对拍（v7.40 Q02 / FR-PS-P06）。

判据：核心 8 形态的方向符号与 pandas-ta-classic（MIT，62 形态原生实现）一致率必须 100%。
两个独立实现同时错成一样的概率极低，因此这条比对能证明「不是我们算歪了」。
"""

from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))

from patterns import engine  # noqa: E402

pytest.importorskip("pandas_ta_classic")

CORE_MAP = {
    "engulfing": "CDL_ENGULFING",
    "morningstar": "CDL_MORNINGSTAR",
    "eveningstar": "CDL_EVENINGSTAR",
    "hammer": "CDL_HAMMER",
    "hangingman": "CDL_HANGINGMAN",
    "shootingstar": "CDL_SHOOTINGSTAR",
    "3whitesoldiers": "CDL_3WHITESOLDIERS",
    "3blackcrows": "CDL_3BLACKCROWS",
}


def _ohlc(n: int = 800, seed: int = 11) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    close = 10 * np.exp(np.cumsum(rng.normal(0, 0.02, n)))
    open_ = np.concatenate([[close[0]], close[:-1]]) * (1 + rng.normal(0, 0.004, n))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.008, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.008, n)))
    idx = pd.date_range("2021-01-04", periods=n, freq="B")
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close,
         "volume": rng.integers(1e5, 1e7, n).astype(float)},
        index=idx,
    )


@pytest.mark.parametrize("pid,pta_col", list(CORE_MAP.items()))
def test_core_pattern_matches_oracle(pid, pta_col):
    """逐个核心形态：方向符号一致率 = 100%，触发次数相同。"""
    df = _ohlc()
    ours = engine.compute_arrays(df, [pid])[pid]
    ref = df.ta.cdl_pattern(name="all")
    assert pta_col in ref.columns, "oracle 缺列: %s" % pta_col
    theirs = ref[pta_col].fillna(0).to_numpy()

    a, b = np.sign(ours), np.sign(theirs)
    mism = int(np.count_nonzero(a != b))
    assert mism == 0, "%s 与 oracle 不一致 %d 根（触发数 ours=%d oracle=%d）" % (
        pid, mism, int(np.count_nonzero(a)), int(np.count_nonzero(b)),
    )


def test_core_set_triggers_in_reasonable_range():
    """核心 8 形态在 800 根上应有产出，且不是每根都触发。"""
    df = _ohlc()
    events = engine.compute_events(df, list(CORE_MAP.keys()))
    assert 10 <= len(events) <= 400, "触发数异常: %d" % len(events)
