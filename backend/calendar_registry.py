#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.28 (PRD FR-7.28-A1): 日历策略注册表 — 日历容器的唯一策略事实来源。

设计要点:
- 内置 4 条策略定义(与历史 qresult 文件名/解析键一一对应), 作为默认数据;
- 可选 ``data/calendar_strategies.json`` 覆盖(按 id/parser_id/aliases 匹配, 深合并),
  新增策略只需写配置, 不改代码;
- 提供 parser 层构建函数(解析配置/overlay 映射), 供 ``data_parser`` 消费;
- ``legacy_mode=true`` 时 data_parser 回退旧解析口径(仅用于回滚)。

对外 API:
  load_registry() / list_calendar_strategies() / get_strategy() /
  resolve_parser_id() / build_parser_config() / parser_to_sdk_map() /
  get_card() / get_provenance() / api_list() / is_legacy_mode()
"""
import copy
import json
import logging
import os
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

SCHEMA_VERSION = "7.28.0"
ENGINE_VERSION = "7.28.0"
REGISTRY_FILENAME = "calendar_strategies.json"

# 内置 4 条 — 唯一允许出现"四个策略名称"的地方 (门禁 gate-calendar-container 白名单)
BUILTIN_STRATEGIES: List[Dict] = [
    {
        "id": "multi_factor",
        "parser_id": "multifactor",
        "aliases": ["multifactor", "multi_factor", "多因子策略", "多因子", "多因子选股"],
        "name": "多因子策略",
        "short_name": "多因子",
        "type": "pool",
        "status": "active",
        "calendar": {"visible": True, "order": 10, "color_token": "gold", "group": "core"},
        "pool": {
            "universe": "all", "top_n": 20, "rebalance": "daily",
            "factors": ["momentum", "quality", "value", "growth", "turnover"],
        },
        "source": {"engine": "strategy_sdk", "engine_version": ENGINE_VERSION,
                   "provenance": "engine", "st_filtered": True},
        "data": {
            "files": ["多因子策略持仓-剔除ST.csv", "多因子策略持仓.csv"],
            "overlay_stem": "多因子策略持仓",
            "use_st_filtered": True,
        },
        "card": {
            "universe": "全市场",
            "rebalance": "每日收盘生成，次日开盘成交",
            "factors": ["区间收益率动量", "估值(PE/PB)", "质量", "成长", "换手率"],
            "known_limits": ["因子字段缺失时按可用维度降权合成"],
            "invalidation": ["行情/基本面数据缺失时不输出排名结论"],
        },
    },
    {
        "id": "sector_rotation",
        "parser_id": "industry_rotation",
        "aliases": ["industry_rotation", "sector_rotation", "行业轮动策略", "行业轮动"],
        "name": "行业轮动策略",
        "short_name": "行业轮动",
        "type": "pool",
        "status": "active",
        "calendar": {"visible": True, "order": 20, "color_token": "blue", "group": "core"},
        "pool": {
            "universe": "all", "top_n": 20, "rebalance": "daily",
            "factors": ["sector_momentum", "stock_momentum"],
        },
        "source": {"engine": "strategy_sdk", "engine_version": ENGINE_VERSION,
                   "provenance": "engine", "st_filtered": True},
        "data": {
            "files": ["行业轮动策略持仓-剔除ST.csv", "行业轮动策略持仓.csv"],
            "overlay_stem": "行业轮动策略持仓",
            "use_st_filtered": True,
        },
        "card": {
            "universe": "全市场",
            "rebalance": "每日收盘生成，次日开盘成交",
            "factors": ["行业区间收益率动量", "个股区间收益率动量"],
            "known_limits": ["行业分类优先取 tushare stock_basic，缺失时按名称关键词近似"],
            "invalidation": ["行业映射缺失超过一半时结论不可用"],
        },
    },
    {
        "id": "index_enhance",
        "parser_id": "index_enhance",
        "aliases": ["index_enhance", "指数增强策略", "指数增强"],
        "name": "指数增强策略",
        "short_name": "指数增强",
        "type": "pool",
        "status": "active",
        "calendar": {"visible": True, "order": 30, "color_token": "purple", "group": "core"},
        "pool": {
            "universe": "all", "top_n": 20, "rebalance": "daily",
            "factors": ["return_momentum", "value"],
        },
        "source": {"engine": "strategy_sdk", "engine_version": ENGINE_VERSION,
                   "provenance": "engine", "st_filtered": True},
        "data": {
            "files": ["指数增强策略持仓-剔除ST.csv", "指数增强策略持仓.csv"],
            "overlay_stem": "指数增强策略持仓",
            "use_st_filtered": True,
        },
        "card": {
            "universe": "全市场",
            "rebalance": "每日收盘生成，次日开盘成交",
            "factors": ["区间收益率动量", "估值(PE)"],
            "benchmark": "沪深300(000300.SH)",
            "known_limits": ["基准序列不可达时退化为全市场相对强弱，不输出超额结论",
                             "跟踪误差约束仅在回测/实盘模板生效"],
            "invalidation": ["基准数据缺失时不出超额结论"],
        },
    },
    {
        "id": "capital_flow",
        "parser_id": "money_flow",
        "aliases": ["money_flow", "capital_flow", "资金流策略", "资金流选股", "资金流"],
        "name": "资金流策略",
        "short_name": "资金流",
        "type": "pool",
        "status": "active",
        "calendar": {"visible": True, "order": 40, "color_token": "green", "group": "core"},
        "pool": {
            "universe": "all", "top_n": 20, "rebalance": "daily",
            "factors": ["net_inflow_ratio"],
        },
        "source": {"engine": "strategy_sdk", "engine_version": ENGINE_VERSION,
                   "provenance": "engine", "st_filtered": True},
        "data": {
            "files": ["资金流策略持仓文件-剔除ST.csv", "资金流策略持仓文件.csv"],
            "overlay_stem": "资金流策略持仓",
            "use_st_filtered": True,
        },
        "card": {
            "universe": "全市场",
            "rebalance": "每日收盘生成，次日开盘成交",
            "factors": ["主力净流入/流通市值", "净流入/成交额(降级)"],
            "known_limits": ["资金流字段缺失时回退动量口径并标注"],
            "invalidation": ["资金流与市值字段同时缺失时不出结论"],
        },
    },
]

# 回滚口径: legacy_mode=true 时 data_parser 使用该静态配置(与 7.27 完全一致)
LEGACY_STRATEGY_CONFIG = {
    "multifactor": {"name": "多因子策略",
                    "files": ["多因子策略持仓-剔除ST.csv", "多因子策略持仓.csv"],
                    "use_st_filtered": True},
    "industry_rotation": {"name": "行业轮动策略",
                          "files": ["行业轮动策略持仓-剔除ST.csv", "行业轮动策略持仓.csv"],
                          "use_st_filtered": True},
    "index_enhance": {"name": "指数增强策略",
                      "files": ["指数增强策略持仓-剔除ST.csv", "指数增强策略持仓.csv"],
                      "use_st_filtered": True},
    "money_flow": {"name": "资金流策略",
                   "files": ["资金流策略持仓文件-剔除ST.csv", "资金流策略持仓文件.csv"],
                   "use_st_filtered": True},
}


def _registry_path() -> str:
    """运行时读取 paths.DATA_DIR (测试可重定向)。"""
    import paths
    return os.path.join(paths.DATA_DIR, REGISTRY_FILENAME)


def _deep_merge(base: Dict, patch: Dict) -> Dict:
    out = copy.deepcopy(base)
    for k, v in (patch or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def _load_overrides() -> Dict:
    """读取可选覆盖文件; 任何异常都回退内置(不得白屏)。"""
    path = _registry_path()
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f) or {}
        if not isinstance(raw, dict):
            raise ValueError("顶层必须为对象")
        return raw
    except Exception as e:
        logger.warning("读取策略注册表覆盖失败, 回退内置 4 策略: %s", e)
        return {}


def is_legacy_mode() -> bool:
    return bool(_load_overrides().get("legacy_mode"))


def load_registry() -> List[Dict]:
    """内置定义 + 覆盖文件 → 完整注册表(未过滤状态)。"""
    overrides = _load_overrides()
    merged: List[Dict] = []
    for base in BUILTIN_STRATEGIES:
        merged.append(copy.deepcopy(base))
    for extra in (overrides.get("strategies") or []):
        if not isinstance(extra, dict):
            continue
        key = _match_index(merged, extra)
        if key is None:
            merged.append(copy.deepcopy(extra))
        else:
            merged[key] = _deep_merge(merged[key], extra)
    # 规范字段: 缺 id/parser_id 的条目视为非法, 丢弃并告警
    out = []
    for item in merged:
        if not item.get("id") or not item.get("parser_id"):
            logger.warning("策略注册表条目缺少 id/parser_id, 已忽略: %s", item)
            continue
        item.setdefault("type", "pool")
        item.setdefault("status", "active")
        item.setdefault("aliases", [])
        item.setdefault("short_name", item.get("name") or item["id"])
        item.setdefault("calendar", {"visible": True, "order": 999, "group": "extra"})
        item.setdefault("source", {"engine": "strategy_sdk",
                                   "engine_version": ENGINE_VERSION,
                                   "provenance": "engine"})
        item.setdefault("data", {"files": [], "use_st_filtered": True})
        out.append(item)
    out.sort(key=lambda x: int((x.get("calendar") or {}).get("order") or 999))
    return out


def _match_index(items: List[Dict], patch: Dict) -> Optional[int]:
    """按 id/parser_id/aliases 找到可覆盖条目。"""
    wanted = {patch.get("id"), patch.get("parser_id")}
    wanted.update(patch.get("aliases") or [])
    wanted.discard(None)
    for i, item in enumerate(items):
        pool = {item.get("id"), item.get("parser_id")}
        pool.update(item.get("aliases") or [])
        if wanted & {x for x in pool if x}:
            return i
    return None


def get_strategy(key: str) -> Optional[Dict]:
    """按 id / parser_id / 别名(含中文展示名)查策略。"""
    if not key:
        return None
    k = str(key).strip()
    for item in load_registry():
        names = {item.get("id"), item.get("parser_id"), item.get("name")}
        names.update(item.get("aliases") or [])
        names.discard(None)
        if k in names:
            return item
    return None


def resolve_parser_id(stem: str) -> Optional[str]:
    """引擎持仓文件名主干/策略别名 → parser 解析键(holdings_data 的 key)。"""
    if not stem:
        return None
    s = str(stem).strip()
    if s.endswith(".csv"):
        s = s[:-4]
    if s.endswith("持仓"):
        s = s[:-2]
    if s.endswith("-剔除ST"):
        s = s[:-5]
    for item in load_registry():
        candidates = {item.get("parser_id"), item.get("id"), item.get("name"),
                      (item.get("data") or {}).get("overlay_stem")}
        candidates.update(item.get("aliases") or [])
        for f in (item.get("data") or {}).get("files") or []:
            candidates.add(os.path.splitext(f)[0])
        candidates = {str(c) for c in candidates if c}
        for c in list(candidates):
            if c.endswith("持仓"):
                candidates.add(c[:-2])
            if c.endswith("-剔除ST"):
                candidates.add(c[:-5])
        if s in candidates:
            return item.get("parser_id")
    return None


def list_calendar_strategies(visible_only: bool = True) -> List[Dict]:
    items = load_registry()
    if visible_only:
        items = [i for i in items
                 if i.get("status") == "active"
                 and (i.get("calendar") or {}).get("visible", True)
                 and i.get("type", "pool") == "pool"]
    return items


def build_parser_config() -> Dict:
    """→ {parser_id: {name, files, use_st_filtered}} (data_parser.STRATEGY_CONFIG 同形)。"""
    if is_legacy_mode():
        logger.warning("策略注册表 legacy_mode=true — 回退 7.27 静态解析配置")
        return copy.deepcopy(LEGACY_STRATEGY_CONFIG)
    cfg = {}
    for item in load_registry():
        data = item.get("data") or {}
        cfg[item["parser_id"]] = {
            "name": item.get("name") or item["parser_id"],
            "files": list(data.get("files") or []),
            "use_st_filtered": bool(data.get("use_st_filtered", True)),
            "sdk_id": item.get("id"),
            "aliases": list(item.get("aliases") or []),
            "status": item.get("status", "active"),
        }
    return cfg


def parser_to_sdk_map() -> Dict[str, str]:
    return {i["parser_id"]: i.get("id") or i["parser_id"]
            for i in load_registry()}


def get_card(parser_id: str, data_cutoff: Optional[str] = None) -> Dict:
    """口径卡 (PRD §3.3)。字段缺失显示"未配置", 不伪造。"""
    item = get_strategy(parser_id)
    if not item:
        return {}
    card = item.get("card") or {}
    pool = item.get("pool") or {}
    src = item.get("source") or {}
    template_only = []
    try:
        from strategy_sdk.registry import registry as _reg
        st = _reg.get(item.get("id"))
        template_only = sorted(getattr(st, "template_only_params", set()) or set())
    except Exception as e:
        logger.debug("策略 %s 模板专属参数读取失败: %s", item.get("id"), e)
    return {
        "id": parser_id,
        "strategy_id": item.get("id"),
        "name": item.get("name"),
        "universe": card.get("universe") or pool.get("universe") or "未配置",
        "top_n": pool.get("top_n"),
        "rebalance": card.get("rebalance") or pool.get("rebalance") or "未配置",
        "factors": list(card.get("factors") or pool.get("factors") or []),
        "benchmark": card.get("benchmark") or "未配置",
        "data_cutoff": data_cutoff or "未配置",
        "engine_version": src.get("engine_version") or ENGINE_VERSION,
        "known_limits": list(card.get("known_limits") or []),
        "invalidation": list(card.get("invalidation") or []),
        "template_only_params": template_only,
        "updated_at": None,
    }


def get_provenance(parser_id: str, as_of: Optional[str] = None,
                   st_filtered: Optional[bool] = None,
                   params_hash: Optional[str] = None,
                   source_kind: Optional[str] = None,
                   generated_at: Optional[str] = None) -> Dict:
    """每条池数据的来源证明 (PRD FR-7.28-B1/B6)。"""
    item = get_strategy(parser_id) or {}
    src = item.get("source") or {}
    return {
        "strategy_id": item.get("id") or parser_id,
        "provenance": source_kind or src.get("provenance") or "engine",
        "engine_version": src.get("engine_version") or ENGINE_VERSION,
        "st_filtered": bool(st_filtered if st_filtered is not None
                            else src.get("st_filtered", False)),
        "params_hash": params_hash,
        "as_of": as_of,
        "generated_at": generated_at,
    }


def api_list() -> List[Dict]:
    """`/api/calendar/strategies` 载荷 — 旧字段 id/name 保留, 新增注册表字段。"""
    out = []
    for item in list_calendar_strategies(visible_only=False):
        if item.get("status") != "active":
            continue
        pid = item.get("parser_id")
        out.append({
            "id": pid,  # 旧字段兼容: 解析键(与 holdings/compare 一致)
            "name": item.get("name"),
            "strategy_id": item.get("id"),
            "parser_id": pid,
            "aliases": list(item.get("aliases") or []),
            "short_name": item.get("short_name"),
            "type": item.get("type", "pool"),
            "status": item.get("status", "active"),
            "calendar": item.get("calendar") or {},
            "pool": item.get("pool") or {},
            "source": item.get("source") or {},
            "card": get_card(pid),
        })
    return out


def schema_version() -> str:
    return SCHEMA_VERSION
