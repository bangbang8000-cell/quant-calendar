#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.28 (PRD FR-7.28-C3): 行业映射提供器 — 替代"按股票代码前缀分 4 类"。

优先级:
  1. 本地缓存 data/industry_map.json
  2. tushare stock_basic.industry(有 token 时), 成功后落盘
  3. 股票名称关键词近似(与行业热力图同一套关键词)

对外: get_industry_map(codes=None, allow_fetch=True) → {code: industry}
"""
import json
import logging
import os
from typing import Dict, Iterable, Optional

logger = logging.getLogger(__name__)

CACHE_FILENAME = "industry_map.json"
UNCLASSIFIED = "未分类"

# 名称关键词兜底(与 api/v1/market.py 行业热力图同口径, 仅作降级)
_KEYWORDS = {
    "银行": ["银行"], "非银金融": ["保险", "证券", "信托", "期货"],
    "食品饮料": ["食品", "饮料", "白酒", "乳业", "调味"],
    "医药生物": ["医药", "制药", "生物", "医疗", "药业"],
    "电子": ["电子", "半导体", "芯片", "集成"],
    "计算机": ["计算机", "软件", "信息", "科技"],
    "电力设备": ["电力", "电气", "新能源", "光伏", "风电", "锂电", "储能", "电池"],
    "汽车": ["汽车", "整车", "零部件"],
    "机械设备": ["机械", "设备", "机器人", "重工"],
    "通信": ["通信", "光缆", "光纤"],
    "有色金属": ["有色", "黄金", "铜", "铝", "稀土", "矿业"],
    "基础化工": ["化工", "化学", "材料"],
    "房地产": ["地产", "置业", "物业"],
    "建筑装饰": ["建筑", "装饰", "基建", "工程"],
    "交通运输": ["交通", "运输", "物流", "港口", "航空", "机场"],
    "国防军工": ["军工", "航天", "兵器", "船舶"],
    "传媒": ["传媒", "广告", "影视", "游戏", "出版"],
    "农林牧渔": ["农业", "林业", "牧业", "渔业", "种业"],
    "钢铁": ["钢铁", "钢"],
    "煤炭": ["煤炭", "煤业"],
    "石油石化": ["石油", "油气", "石化"],
    "纺织服装": ["纺织", "服装", "服饰"],
    "商贸零售": ["商业", "零售", "百货", "超市"],
    "社会服务": ["旅游", "酒店", "餐饮", "教育"],
    "公用事业": ["公用", "水务", "燃气", "环保"],
    "家用电器": ["家电", "电器"],
}


def _cache_path() -> str:
    import paths
    return os.path.join(paths.DATA_DIR, CACHE_FILENAME)


def _load_cache() -> Dict[str, str]:
    path = _cache_path()
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f) or {}
        return {str(k): str(v) for k, v in raw.items() if k and v}
    except Exception as e:
        logger.warning("读取行业映射缓存失败: %s", e)
        return {}


def _save_cache(mapping: Dict[str, str]) -> None:
    try:
        path = _cache_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(mapping, f, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception as e:
        logger.warning("写入行业映射缓存失败: %s", e)


def _fetch_tushare() -> Dict[str, str]:
    """tushare stock_basic.industry; 无 token/不可达时返回空(静默降级)。"""
    try:
        from stock_info import _get_tushare_token
        token = _get_tushare_token()
        if not token:
            return {}
        import tushare as ts
        pro = ts.pro_api(token)
        df = pro.stock_basic(exchange="", list_status="L",
                             fields="ts_code,name,industry")
        if df is None or len(df) == 0:
            return {}
        out = {}
        for _, row in df.iterrows():
            code = str(row.get("ts_code") or "").strip()
            ind = str(row.get("industry") or "").strip()
            if code and ind:
                out[code] = ind
        return out
    except Exception as e:
        logger.info("tushare 行业分类不可用, 使用缓存/关键词降级: %s", e)
        return {}


def _name_of(code: str) -> str:
    try:
        from stock_info import stock_manager
        return stock_manager.get_name(code) or ""
    except Exception:
        return ""


def _kw_industry(code: str, name: Optional[str] = None) -> str:
    n = name if name is not None else _name_of(code)
    for industry, kws in _KEYWORDS.items():
        for kw in kws:
            if kw in n:
                return industry
    return UNCLASSIFIED


def get_industry_map(codes: Optional[Iterable[str]] = None,
                     allow_fetch: bool = True) -> Dict[str, str]:
    """返回 {股票代码: 行业名}; 未知代码归入"未分类"(不伪造)。"""
    mapping = _load_cache()
    wanted = [str(c) for c in (codes or []) if c] if codes is not None else None
    if allow_fetch:
        need_fetch = (not mapping) if wanted is None else any(c not in mapping for c in wanted)
        if need_fetch:
            fetched = _fetch_tushare()
            if fetched:
                mapping.update(fetched)
                _save_cache(mapping)
    if wanted is None:
        return dict(mapping)
    out = {}
    for c in wanted:
        out[c] = mapping.get(c) or _kw_industry(c)
    return out


def industry_coverage(mapping: Dict[str, str]) -> Dict:
    """覆盖率摘要, 供策略降级判断与口径卡标注。"""
    total = len(mapping or {})
    unclassified = sum(1 for v in (mapping or {}).values() if v == UNCLASSIFIED)
    return {
        "total": total,
        "industries": len({v for v in (mapping or {}).values() if v != UNCLASSIFIED}),
        "unclassified": unclassified,
        "coverage": (1 - unclassified / total) if total else 0.0,
    }
