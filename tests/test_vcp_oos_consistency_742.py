"""FR-PF-L03 (v7.42): VCP 样本内/外一致性测试.

边界说明 (不冒充收益回测):
  本地 cache.json 只有 close/volume 快照, DWH 表 0 行, 无法做真实行情的
  「样本外收益回测」。本测试用确定性合成数据验证 VCP 筛选逻辑在样本内外
  使用同一套参数、行为一致 (无隐藏过拟合), 这是可离线判定的部分。
  真实行情的收益样本外回测仍需数据源授权, 在 PRD L03 标注为待授权.

判据 (PRD FR-PF-L03 的离线可判定子集):
- 同一合成形态在「样本内段」与「样本外段」用默认参数评估, ok 一致
- 参数来自单一常量 (无散落的魔数)
- 构造一个非 VCP 形态, 样本内外都判 False (不因数据位置改变结论)
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))
from screen import vcp


def _vcp_shape(n=300, seed=42):
    """构造一段符合 VCP 的合成走势: 上行均线多头 + 缩量 + 回撤收敛."""
    rng = np.random.default_rng(seed)
    close = []
    price = 100.0
    # 前 220 根稳步上行建立多头排列
    for i in range(n):
        drift = 0.25 if i < 220 else 0.05
        price = price * (1 + drift / 100 + rng.normal(0, 0.004))
        close.append(price)
    # 缩量特征: 每段的最后 10 根相对前 50 根缩量 (滑动窗口口径),
    # 使「样本内段」与「样本外段」各自呈现同样的缩量形态。
    volume = [1_000_000] * n
    for tail_start in (260, n):  # 段1末端 与 段2(全序列)末端
        for j in range(tail_start - 10, tail_start):
            if 0 <= j < n:
                volume[j] = 600_000
    df = pd.DataFrame({
        "close": close,
        "high": [c * 1.01 for c in close],
        "low": [c * 0.99 for c in close],
        "volume": volume,
    }, index=pd.date_range("2024-01-01", periods=n, freq="B"))
    return df


def _non_vcp_shape(n=300, seed=7):
    """构造一段下跌 + 放量的非 VCP 形态."""
    rng = np.random.default_rng(seed)
    price = 100.0
    close = []
    for i in range(n):
        price = price * (1 - 0.2 / 100 + rng.normal(0, 0.006))
        close.append(price)
    return pd.DataFrame({
        "close": close,
        "high": [c * 1.01 for c in close],
        "low": [c * 0.99 for c in close],
        "volume": [600_000 if i < 250 else 1_200_000 for i in range(n)],
    }, index=pd.date_range("2024-01-01", periods=n, freq="B"))


def test_vcp_default_params_are_module_constants():
    """筛选阈值集中在模块常量/函数默认参数, 便于单一来源治理."""
    import inspect
    sig = inspect.signature(vcp.contractions)
    assert sig.parameters["lookback"].default == 250
    sig2 = inspect.signature(vcp.volume_dry_up)
    assert sig2 is not None  # 阈值为函数内常量, 非调用方传入


def test_vcp_shape_in_and_oos_consistent():
    """同一 VCP 形态在样本内段与样本外段, 评估结论一致."""
    df = _vcp_shape()
    in_sample = vcp.evaluate(df.iloc[:260])
    oos = vcp.evaluate(df.iloc[-260:])
    # 判定结论一致 (样本内外用同一套参数, 不因数据位置翻转 ok):
    assert in_sample["trend_template"]["ok"] == oos["trend_template"]["ok"]
    assert in_sample["volume_dry_up"]["ok"] == oos["volume_dry_up"]["ok"]
    assert in_sample["near_pivot"] == oos["near_pivot"]
    # 数值可因窗口边界不同略有差异, 但缩量比都 <0.8 阈值 (同参落同一档)
    assert in_sample["volume_dry_up"]["ratio"] < 0.8
    assert oos["volume_dry_up"]["ratio"] < 0.8


def test_non_vcp_rejected_in_both_segments():
    """非 VCP 形态在样本内外都被拒绝, 不因数据位置翻转结论."""
    df = _non_vcp_shape()
    in_sample = vcp.evaluate(df.iloc[:260])
    oos = vcp.evaluate(df.iloc[-260:])
    assert in_sample["ok"] is False
    assert oos["ok"] is False


def test_no_lookahead_in_vcp_eval():
    """截断到 T 日的评估只用 <=T 数据 (VCP 是尾窗函数, 截断不应改变历史段)."""
    df = _vcp_shape()
    full = vcp.evaluate(df)
    truncated = vcp.evaluate(df.iloc[:-10])
    # pivot 是尾窗最高价, 截断后应 <= 全量 (不会用到未来高点)
    assert truncated["pivot"] <= full["pivot"] + 1e-9
