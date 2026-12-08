#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V5.0.2 T-5.0.21: 成本模型 2.0 (cost_model.py) — 可插拔

A 股交易成本四要素: 印花税(仅卖出) / 佣金(双边) / 滑点 / 冲击成本。
- CostConfig: 可插拔配置 (default 常规 / conservative 保守), scaled(factor) 成本敏感度缩放
- CostModel: compute_trade(notional, is_buy) 单笔; turnover_rate() 换手成本率; round_trip_rate() 满换手单边成本
- 换手率 T 成本 ≈ T × (佣金+滑点+冲击 + 印花税/2)  [买卖各半近似]
- 接入: strategy_sdk.backtest_holdings / backtest.BacktestEngine (cost_model 参数, 缺省兼容旧费率)

测试: tests/test_cost_model.py (含成本敏感度, PTrade 对拍语义)。
"""
from dataclasses import dataclass


@dataclass
class CostConfig:
    """成本配置 (可插拔)。"""
    commission_rate: float = 0.0003   # 佣金 万3 (双边)
    stamp_duty_rate: float = 0.0005   # 印花税 万5 (仅卖出)
    slippage: float = 0.0005          # 滑点 0.05% (V5.1.2 T-5.1.21: 单边成本落 0.1-0.15%)
    impact: float = 0.0003            # 冲击成本 0.03%
    min_commission: float = 5.0       # 单笔最低佣金 (元)
    # v7.32 FR-1: 过户费（2022-04 起沪深 A 股统一 成交额 0.001%，**双边**）
    transfer_fee_rate: float = 0.00001

    def scaled(self, factor: float) -> "CostConfig":
        """全部费率 × factor (成本敏感度分析用)。"""
        return CostConfig(
            commission_rate=self.commission_rate * factor,
            stamp_duty_rate=self.stamp_duty_rate * factor,
            slippage=self.slippage * factor,
            impact=self.impact * factor,
            min_commission=self.min_commission,
            transfer_fee_rate=self.transfer_fee_rate * factor,
        )


DEFAULT_CONFIG = CostConfig()
CONSERVATIVE_CONFIG = CostConfig(commission_rate=0.0005, stamp_duty_rate=0.0005,
                                 slippage=0.0015, impact=0.001, min_commission=5.0)


@dataclass
class TradeCost:
    """单笔交易成本分解 (金额 + 相对成交额费率)。"""
    commission: float = 0.0
    stamp_duty: float = 0.0
    slippage: float = 0.0
    impact: float = 0.0
    transfer_fee: float = 0.0
    notional: float = 0.0

    @property
    def total(self) -> float:
        return (self.commission + self.stamp_duty + self.slippage
                + self.impact + self.transfer_fee)

    @property
    def total_rate(self) -> float:
        return self.total / self.notional if self.notional > 0 else 0.0


class CostModel:
    """可插拔成本模型: 单笔 / 换手 / 满换手单边成本率。"""

    def __init__(self, config: CostConfig = None):
        self.config = config if config is not None else DEFAULT_CONFIG

    def compute_trade(self, notional: float, is_buy: bool) -> TradeCost:
        """单笔交易成本 (notional=成交额, is_buy=是否买入)。"""
        notional = max(0.0, float(notional or 0))
        commission = max(notional * self.config.commission_rate,
                         self.config.min_commission if notional > 0 else 0.0)
        stamp_duty = notional * self.config.stamp_duty_rate if not is_buy else 0.0
        slippage = notional * self.config.slippage
        impact = notional * self.config.impact
        # v7.32 FR-1: 过户费双边（买卖都收），最低佣金只作用于佣金本身
        transfer_fee = notional * self.config.transfer_fee_rate
        return TradeCost(commission=commission, stamp_duty=stamp_duty,
                         slippage=slippage, impact=impact,
                         transfer_fee=transfer_fee, notional=notional)

    def turnover_rate(self) -> float:
        """单位换手 (|权重变化| 之和=1) 的成本率: 佣金+滑点+冲击 + 印花税/2 (买卖各半)。"""
        c = self.config
        return (c.commission_rate + c.slippage + c.impact
                + c.transfer_fee_rate + c.stamp_duty_rate / 2)

    def round_trip_rate(self) -> float:
        """100% 满换手单边成本率: 2×佣金 + 印花税 + 2×滑点 + 2×冲击。"""
        c = self.config
        return (2 * c.commission_rate + c.stamp_duty_rate
                + 2 * c.slippage + 2 * c.impact + 2 * c.transfer_fee_rate)

    def sensitivity(self, factors=(1.0, 2.0, 3.0)) -> dict:
        """成本敏感度: {factor: 满换手单边成本率 × factor}。"""
        base = self.round_trip_rate()
        return {float(f): base * float(f) for f in factors}


# ==================== v7.32 FR-1: 成本/资金单一档案 (CostProfile) ====================

#: 全站默认初始资金（单一来源；遗留 ``BacktestEngine`` 的 10 万默认值由 FR-1 归一到此处）
DEFAULT_INITIAL_CAPITAL = 1_000_000.0

PROFILE_STANDARD = 'standard'
PROFILE_CONSERVATIVE = 'conservative'


@dataclass
class CostProfile:
    """一套完整的资金 + 费用口径。

    v7.32 之前全站有 4 条回测路径 × 各自的资金/滑点默认值（10 万 vs 100 万、
    千 1 vs 万 5），同一份持仓能算出不同收益且**页面上都看不出来**。本类把
    "资金 + 佣金 + 印花 + 过户费 + 滑点 + 冲击 + 最低佣金"收成一份档案，
    并要求回测结果按 :meth:`describe` 原样回显（FR-1 验收：字段缺一即不合格）。

    ``conservative`` 档不是装饰：v7.32 把 API 实传的千 1 滑点归一到万 5 会让
    收益**变好**，为防"调参让它好看"，验收要求两档都跑并分别展示。
    """

    name: str
    config: CostConfig
    initial_capital: float = DEFAULT_INITIAL_CAPITAL
    note: str = ''

    def describe(self) -> dict:
        """回显用字典 —— 直接放进回测结果 ``cost_profile`` 字段。"""
        c = self.config
        model = CostModel(c)
        return {
            'name': self.name,
            'initial_capital': float(self.initial_capital),
            'commission_rate': c.commission_rate,
            'stamp_duty_rate': c.stamp_duty_rate,
            'transfer_fee_rate': c.transfer_fee_rate,
            'slippage': c.slippage,
            'impact': c.impact,
            'min_commission': c.min_commission,
            # 两个派生口径必须一起回显：单看基础费率算不出"换手一次付多少钱"
            'turnover_rate': round(model.turnover_rate(), 6),
            'round_trip_rate': round(model.round_trip_rate(), 6),
            'note': self.note,
        }


COST_PROFILES = {
    PROFILE_STANDARD: CostProfile(
        name=PROFILE_STANDARD,
        config=DEFAULT_CONFIG,
        note='常规档：沿用仓库现值 + 补过户费万 0.1（双边）',
    ),
    PROFILE_CONSERVATIVE: CostProfile(
        name=PROFILE_CONSERVATIVE,
        config=CONSERVATIVE_CONFIG,
        note='保守档：佣金万 5 / 滑点 0.15% / 冲击 0.10%，用于双档披露',
    ),
}


def get_cost_profile(name: str = PROFILE_STANDARD) -> CostProfile:
    """按名取档；未知档位 **抛 ValueError**（不静默回退到默认档）。"""
    key = str(name or PROFILE_STANDARD).strip().lower()
    if key not in COST_PROFILES:
        raise ValueError(
            f'未知成本档位: {name!r}（可用: {", ".join(sorted(COST_PROFILES))}）')
    return COST_PROFILES[key]


def describe_all_profiles() -> dict:
    """全部档位的回显字典 —— 供页面"口径说明"与双档对比直接消费。"""
    return {k: v.describe() for k, v in COST_PROFILES.items()}
