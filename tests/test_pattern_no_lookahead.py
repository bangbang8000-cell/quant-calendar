#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""未来函数门禁（v7.40 Q01 / FR-PS-07）。

判据：把数据截断到 T 日重算，T 日及之前的所有形态事件必须与全量计算逐根一致。
这是本产品线唯一不可降级的质量门槛：任何"事后诸葛"的信号都会在这里被打红。
"""

from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))

from patterns import catalog, context, engine  # noqa: E402


def _ohlc(n: int = 400, seed: int = 13) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    close = 10 * np.exp(np.cumsum(rng.normal(0, 0.02, n)))
    open_ = np.concatenate([[close[0]], close[:-1]]) * (1 + rng.normal(0, 0.004, n))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.008, n)))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.008, n)))
    idx = pd.date_range("2022-01-03", periods=n, freq="B")
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close,
         "volume": rng.integers(1e5, 1e7, n).astype(float)},
        index=idx,
    )


def _sig(df: pd.DataFrame, ids) -> list:
    return [(e["date"], e["pattern_id"], e["direction"]) for e in engine.compute_events(df, ids)]


@pytest.mark.parametrize("cut_frac", [0.55, 0.7, 0.85])
def test_no_lookahead_on_truncation(cut_frac):
    """截断到 T 后重算，T 及之前信号与全量完全一致。"""
    df = _ohlc(400)
    ids = catalog.all_ids()
    full = _sig(df, ids)
    cut = int(len(df) * cut_frac)
    cutoff_date = df.index[cut - 1].strftime("%Y%m%d")
    partial = _sig(df.iloc[:cut], ids)

    full_before = [s for s in full if s[0] <= cutoff_date]
    assert partial == full_before, (
        "未来函数！截断重算与全量在 T<=%s 上不一致：partial=%d full=%d"
        % (cutoff_date, len(partial), len(full_before))
    )


def test_no_lookahead_ctx_levels():
    """上下文等级同样不得使用未来数据。"""
    df = _ohlc(400)
    cut = 300
    cutoff_date = df.index[cut - 1].strftime("%Y%m%d")

    full_ctx = context.build_context(df)
    part_ctx = context.build_context(df.iloc[:cut])

    for d, v in part_ctx.items():
        assert d in full_ctx, "截断后多出的日期: %s" % d
        assert v == full_ctx[d], "上下文在 %s 不一致: %s vs %s" % (d, v, full_ctx[d])
    # 全量里 T 之后的日期不应出现在截断结果中
    assert all(d <= cutoff_date for d in part_ctx)


def test_first_bars_are_zero_not_backfilled():
    """序列起始处不足 lookback 时必须为 0，不得回填。"""
    df = _ohlc(150)
    arrays = engine.compute_arrays(df, ["morningstar", "eveningstar", "3whitesoldiers"])
    for pid, arr in arrays.items():
        # 晨星/暮星 lookback 为 2，三白兵为 2；前 2 根必须为 0
        assert arr[0] == 0 and arr[1] == 0, pid
