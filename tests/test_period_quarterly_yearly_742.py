"""FR-PF-L06 (v7.42): 季/年线聚合口径验证.

边界说明: 与「数据源季线/年线」的真值对拍需真实行情与复权口径, 属外部授权项;
本测试验证 periods.py 的聚合规则符合其声明口径 (open首/close末/high max/
low min/volume sum, 日期=周期最后交易日), 这是可离线判定的部分.

判据 (PRD FR-PF-L06 离线子集):
- 已知月度数据点聚合到季线, OHLCV 逐字段符合口径
- 已知数据点聚合到年线, 同上
- 日期取该周期最后一个交易日 (非日历季末/年末)
"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
from periods import resample


def _fixture_df():
    """构造 2024 年两个季度的已知日线数据 (每季 3 根, 值明确)."""
    rows = [
        ("2024-01-02", 10, 12, 9, 11, 100),   # Q1
        ("2024-02-05", 11, 15, 10, 14, 200),
        ("2024-03-28", 14, 16, 13, 15, 150),
        ("2024-04-01", 15, 18, 14, 17, 120),  # Q2
        ("2024-06-27", 17, 20, 16, 19, 130),
        ("2024-06-28", 19, 21, 18, 20, 140),
    ]
    df = pd.DataFrame(rows, columns=["date", "open", "high", "low", "close", "volume"])
    df.index = pd.to_datetime(df["date"])
    return df.drop(columns=["date"])


def test_quarterly_ohlcv_semantics():
    """季线聚合逐字段符合口径: open首/close末/high max/low min/volume sum."""
    q = resample(_fixture_df(), "quarterly")
    assert len(q) == 2
    q1 = q.iloc[0]
    assert q1["open"] == 10        # Q1 首根 open
    assert q1["close"] == 15       # Q1 末根 close
    assert q1["high"] == 16        # max(12,15,16)
    assert q1["low"] == 9          # min(9,10,13)
    assert q1["volume"] == 450     # 100+200+150


def test_yearly_ohlcv_semantics():
    """年线聚合: 全年 open首/close末/high max/low min/volume sum."""
    y = resample(_fixture_df(), "yearly")
    assert len(y) == 1
    row = y.iloc[0]
    assert row["open"] == 10
    assert row["close"] == 20
    assert row["high"] == 21
    assert row["low"] == 9
    assert row["volume"] == 840    # 100+200+150+120+130+140


def test_period_date_is_last_trading_day():
    """季线日期取该周期最后一个交易日, 不是日历季末 (3-31 / 6-30)."""
    q = resample(_fixture_df(), "quarterly")
    dates = [d.strftime("%Y-%m-%d") for d in q.index]
    assert dates == ["2024-03-28", "2024-06-28"]


def test_daily_passthrough():
    """daily 原样返回, 不改变行数与值."""
    df = _fixture_df()
    out = resample(df, "daily")
    assert out is df
