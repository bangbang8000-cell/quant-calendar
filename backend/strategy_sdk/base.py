#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
策略 SDK 核心抽象 (FR: 策略研究 P0)
- ParamSpec: 参数声明, 驱动前端表单 + PTrade 模板填充(同源)
- DataPortal: 数据访问层协议, 研究端(三源)与 PTrade 端(get_history)双端注入
- BaseStrategy: 策略 = 声明 + 执行(generate_signals) + 导出(to_ptrade_code)
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Protocol

import pandas as pd


# ---------- 参数声明 ----------

_ALLOWED_TYPES = {"int", "float", "str", "enum", "bool"}


@dataclass
class ParamSpec:
    """策略参数声明 —— 同一份声明驱动: 前端 schema 表单 + PTrade 模板变量填充"""
    key: str
    label: str
    type: str                       # int | float | str | enum | bool
    default: Any
    min: Optional[float] = None
    max: Optional[float] = None
    step: Optional[float] = None
    options: Optional[List[str]] = None      # enum 时使用
    ptrade_var: Optional[str] = None         # 对应 PTrade 模板中的变量名
    description: str = ""

    def __post_init__(self):
        if self.type not in _ALLOWED_TYPES:
            raise ValueError(f"ParamSpec 类型 {self.type!r} 不支持, 允许: {sorted(_ALLOWED_TYPES)}")

    def to_schema(self) -> Dict[str, Any]:
        """转为前端可渲染的 JSON schema (零构建表单契约)"""
        s: Dict[str, Any] = {
            "key": self.key,
            "label": self.label,
            "type": self.type,
            "default": self.default,
            "description": self.description,
        }
        if self.min is not None:
            s["min"] = self.min
        if self.max is not None:
            s["max"] = self.max
        if self.step is not None:
            s["step"] = self.step
        if self.options:
            s["options"] = self.options
        return s

    def validate(self, value: Any) -> Any:
        """校验并归一化参数值"""
        if self.type == "int":
            v = int(value)
            if self.min is not None and v < self.min:
                raise ValueError(f"{self.key} 不能小于 {self.min}")
            if self.max is not None and v > self.max:
                raise ValueError(f"{self.key} 不能大于 {self.max}")
            return v
        if self.type == "float":
            v = float(value)
            if self.min is not None and v < self.min:
                raise ValueError(f"{self.key} 不能小于 {self.min}")
            if self.max is not None and v > self.max:
                raise ValueError(f"{self.key} 不能大于 {self.max}")
            return v
        if self.type == "enum":
            if value not in (self.options or []):
                raise ValueError(f"{self.key} 必须是 {self.options} 之一")
            return value
        if self.type == "bool":
            if isinstance(value, str):
                return value.lower() in ("1", "true", "yes", "on")
            return bool(value)
        return str(value)


# P2: PT 策略生成三要素公共参数 (选股范围/择时/风控) — 所有策略统一复用,
# 与模板占位符同源, 保证前端 schema 与 PTrade 代码一致
COMMON_TRADING_PARAMS: List[ParamSpec] = [
    # ---- 选股范围 ----
    ParamSpec(key="universe_source", label="选股范围", type="enum",
              default="universe", options=["universe", "index"],
              ptrade_var="universe_source",
              description="universe=自定义股票池, index=指数成分股"),
    ParamSpec(key="universe_codes", label="自定义股票池", type="str",
              default="600000.SH,600004.SH,600519.SH,601318.SH,600036.SH,601166.SH,600030.SH,601888.SH",
              ptrade_var="universe_codes",
              description="逗号分隔股票代码, universe_source=universe 时生效"),
    ParamSpec(key="index_code", label="成分股指数", type="enum",
              default="000300.SH", options=["000300.SH", "000905.SH", "000852.SH"],
              ptrade_var="index_code",
              description="universe_source=index 时选该指数成分股"),
    # ---- 择时 ----
    ParamSpec(key="timing_enabled", label="市场择时", type="bool", default=True,
              ptrade_var="timing_enabled",
              description="开启后: 择时指数收盘价跌破均线时空仓/降仓, 规避系统性下行"),
    ParamSpec(key="timing_index", label="择时基准指数", type="enum",
              default="000300.SH", options=["000300.SH", "000905.SH", "000852.SH"],
              ptrade_var="timing_index",
              description="市场择时用的指数(判断大盘趋势)"),
    ParamSpec(key="timing_ma_window", label="择时均线周期", type="int",
              default=20, min=5, max=120, step=5,
              ptrade_var="timing_ma_window",
              description="指数 N 日均线: 收盘价在其上方持仓, 跌破空仓"),
    # ---- 风控 ----
    ParamSpec(key="stop_loss_pct", label="单票止损比例", type="float",
              default=0.08, min=0.01, max=0.30, step=0.01,
              ptrade_var="stop_loss_pct",
              description="持仓个股相对买入价跌幅达该比例时强制卖出 (0.08=8%)"),
    ParamSpec(key="take_profit_pct", label="单票止盈比例", type="float",
              default=0.15, min=0.01, max=0.50, step=0.01,
              ptrade_var="take_profit_pct",
              description="持仓个股相对买入价涨幅达该比例时止盈卖出 (0.15=15%)"),
    ParamSpec(key="max_drawdown_pct", label="账户最大回撤止损", type="float",
              default=0.20, min=0.05, max=0.60, step=0.05,
              ptrade_var="max_drawdown_pct",
              description="账户净值相对峰值回撤达该比例时全部清仓并停止开仓 (0.20=20%)"),
]


@dataclass
class FactorSpec:
    """因子声明

    v7.19 (FR-9): 增 label / category_cn —— 中文模式下不再把 `mom20 (technical)` 原样透出。
    两者留空时由 strategy_sdk/labels.py 兜底填充（注册表输出处统一处理）。
    """
    name: str
    category: str                   # valuation | fundamental | capital | sentiment | technical
    inputs: List[str] = field(default_factory=list)
    params: Dict[str, Any] = field(default_factory=dict)
    label: str = ''                 # 中文因子名，如「20日动量」
    category_cn: str = ''           # 中文类别，如「技术面」


# ---------- 数据访问层协议 ----------

class DataPortal(Protocol):
    """数据访问层 —— 因子代码只依赖此协议, 不感知具体数据源。
    研究端: 三源 data_sources 实现; PTrade 端: get_history/get_fundamentals 实现。"""

    def get_panel(self, fields: List[str], start: str, end: str,
                  universe: Optional[List[str]] = None) -> pd.DataFrame:
        """返回 MultiIndex(date, symbol) 面板, 列含请求的 fields。
        契约: 只允许请求 end <= 当前评估日(防前视)。"""
        ...


class StrategyContext:
    """策略执行上下文: 数据门户 + 参数 + 评估日"""

    def __init__(self, portal: DataPortal, params: Dict[str, Any], as_of: str,
                 max_workers: int = 1, universe: Optional[List[str]] = None,
                 start: Optional[str] = None):
        self.portal = portal
        self.params = params
        self.as_of = as_of          # YYYY-MM-DD, 信号只可用 <= as_of 的数据
        self.max_workers = max_workers   # v3.21: 全池取数并发度(默认1串行)
        # v7.32 FR-9/FR-10: 选股池与取数起点由**请求**驱动，不再由各策略硬编码
        self.universe = list(universe) if universe else None
        self.start = str(start) if start else None

    def panel(self, fields: List[str], start: str = None,
              universe: Optional[List[str]] = None) -> pd.DataFrame:
        """取数(自动限制 end=as_of, 防前视)。

        v7.32 FR-9（窗口）：策略传的 ``start`` 是它自己的指标窗口（120~400 日），
        历史实现里这个值**盖住了**用户请求的区间 —— 实测多因子请求 18 个月只得
        39 个交易日，于是 ``annual_return`` 恒 null、"结论不可信"横幅永久亮着。
        现改为：请求区间更早时取更早者（``min``），用户选多长就真跑多长。
        区间头部若干日会被指标预热消耗，这是正常代价，已在 PRD §3 声明。

        v7.32 FR-10（池）：``universe`` 缺省取 ``self.universe`` —— 历史实现里
        12/16 个策略调 ``ctx.panel`` 不传池，而 DataPortal 见到空池直接返回
        空 DataFrame，于是这些策略的回测**恒空、从不报错**。
        """
        effective_start = str(start) if start else None
        if self.start:
            effective_start = (min(effective_start, self.start)
                               if effective_start else self.start)
        effective_universe = universe if universe else self.universe
        return self.portal.get_panel(fields, effective_start, self.as_of,
                                     effective_universe, max_workers=self.max_workers)


# ---------- 策略基类 ----------

class BaseStrategy(ABC):
    """策略基类: 声明 + 执行 + 导出"""

    id: str = ""
    name: str = ""
    version: str = "0.1.0"
    description: str = ""
    param_specs: List[ParamSpec] = []
    factor_specs: List[FactorSpec] = []
    ptrade_template: str = "multi_factor.py.j2"   # 模板文件名(按策略类型)

    # ---- 参数 ----

    def params_schema(self) -> List[Dict[str, Any]]:
        return [p.to_schema() for p in self.param_specs]

    def validate_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """校验并入默认值"""
        merged: Dict[str, Any] = {}
        for spec in self.param_specs:
            raw = params.get(spec.key, spec.default)
            merged[spec.key] = spec.validate(raw)
        return merged

    def context(self, portal: 'DataPortal', params: Dict[str, Any], as_of: str,
                universe: Optional[List[str]] = None,
                start: Optional[str] = None) -> StrategyContext:
        """便捷构造执行上下文(参数自动校验并入默认)"""
        return StrategyContext(portal=portal, params=self.validate_params(params),
                               as_of=as_of, universe=universe, start=start)

    # ---- 信号 ----

    @abstractmethod
    def generate_signals(self, ctx: StrategyContext) -> pd.DataFrame:
        """返回持仓矩阵: index=日期(升序), columns=股票代码(.SH/.SZ), 值=目标权重或 0/1。
        PTrade 语义: 每日收盘生成, 次日按此调仓(= set_universe 目标)。"""

    # ---- PTrade 导出 ----

    def to_ptrade_code(self, params: Dict[str, Any]) -> str:
        """模板填充 + 静态校验, 返回可直接粘贴进 PTrade 终端的代码"""
        from strategy_sdk.ptrade import (convert_code_format, render_ptrade_code,
                                         validate_ptrade_code)
        validated = self.validate_params(params)
        # 代码格式转换: 研究端 .SH/.SZ → PTrade .SS/.SZ (硬约束 §5.5)
        for k, v in list(validated.items()):
            if not isinstance(v, str):
                continue
            if "," not in v and (v.upper().endswith(".SH") or v.upper().endswith(".SZ")):
                # 单个代码: 直接转换
                validated[k] = convert_code_format(v)
            elif ".SH" in v.upper() or ".SZ" in v.upper():
                # 逗号分隔的多代码串(如 universe_codes): 逐段转换
                validated[k] = ",".join(
                    convert_code_format(seg.strip()) if (".SH" in seg.upper() or ".SZ" in seg.upper())
                    else seg.strip()
                    for seg in v.split(","))
        code = render_ptrade_code(self.ptrade_template, validated)
        errors = validate_ptrade_code(code)
        if errors:
            raise ValueError("PTrade 代码静态校验失败: " + "; ".join(errors))
        return code
