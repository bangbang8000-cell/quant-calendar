#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""形态目录（v7.40 FR-PS-P02 / FR-PS-U07）。

单一事实源：形态 id / TA-Lib 函数 / 中文名 / 方向 / 是否默认 / 图上缩写。
页面、接口、测试一律读本表，禁止在别处再写一套映射。

方向约定：1=看涨, -1=看跌, 0=双向（由 TA-Lib 返回值符号决定）。
缩写：图上「方向箭头 + 2 字缩写」用（FR-PS-U07），未给缩写的形态退化为纯箭头。
"""

from __future__ import annotations

from typing import Dict, List

# id 用小写无前缀命名（与 TA-Lib 函数名去 CDL 前缀对应），接口对外用它。
CATALOG: List[Dict] = [
    # ---- 默认集（8 种，FR-PS-P03）----
    {"id": "engulfing", "fn": "CDLENGULFING", "cn": "吞没形态", "direction": 0, "default": True, "abbr": "吞没"},
    {"id": "morningstar", "fn": "CDLMORNINGSTAR", "cn": "晨星", "direction": 1, "default": True, "abbr": "晨星"},
    {"id": "eveningstar", "fn": "CDLEVENINGSTAR", "cn": "暮星", "direction": -1, "default": True, "abbr": "暮星"},
    {"id": "hammer", "fn": "CDLHAMMER", "cn": "锤子线", "direction": 1, "default": True, "abbr": "锤子"},
    {"id": "hangingman", "fn": "CDLHANGINGMAN", "cn": "上吊线", "direction": -1, "default": True, "abbr": "上吊"},
    {"id": "shootingstar", "fn": "CDLSHOOTINGSTAR", "cn": "射击之星", "direction": -1, "default": True, "abbr": "射击"},
    {"id": "3whitesoldiers", "fn": "CDL3WHITESOLDIERS", "cn": "三白兵", "direction": 1, "default": True, "abbr": "三白"},
    {"id": "3blackcrows", "fn": "CDL3BLACKCROWS", "cn": "三黑鸦", "direction": -1, "default": True, "abbr": "三黑"},
    # ---- 候选池（其余 53 种，默认关）----
    {"id": "2crows", "fn": "CDL2CROWS", "cn": "两只乌鸦", "direction": -1, "default": False, "abbr": "两鸦"},
    {"id": "3inside", "fn": "CDL3INSIDE", "cn": "三内升", "direction": 0, "default": False, "abbr": "三内"},
    {"id": "3linestrike", "fn": "CDL3LINESTRIKE", "cn": "三线打击", "direction": 0, "default": False, "abbr": "三打"},
    {"id": "3outside", "fn": "CDL3OUTSIDE", "cn": "三外升", "direction": 0, "default": False, "abbr": "三外"},
    {"id": "3starsinsouth", "fn": "CDL3STARSINSOUTH", "cn": "南方三星", "direction": 1, "default": False, "abbr": "南三"},
    {"id": "abandonedbaby", "fn": "CDLABANDONEDBABY", "cn": "弃婴", "direction": 0, "default": False, "abbr": "弃婴"},
    {"id": "advanceblock", "fn": "CDLADVANCEBLOCK", "cn": "推进块", "direction": -1, "default": False, "abbr": "推进"},
    {"id": "belthold", "fn": "CDLBELTHOLD", "cn": "腰带线", "direction": 0, "default": False, "abbr": "腰带"},
    {"id": "breakaway", "fn": "CDLBREAKAWAY", "cn": "脱离", "direction": 0, "default": False, "abbr": "脱离"},
    {"id": "closingmarubozu", "fn": "CDLCLOSINGMARUBOZU", "cn": "收盘秃头", "direction": 0, "default": False, "abbr": "收秃"},
    {"id": "concealbabyswall", "fn": "CDLCONCEALBABYSWALL", "cn": "藏婴吞没", "direction": 1, "default": False, "abbr": "藏婴"},
    {"id": "counterattack", "fn": "CDLCOUNTERATTACK", "cn": "反击线", "direction": 0, "default": False, "abbr": "反击"},
    {"id": "darkcloudcover", "fn": "CDLDARKCLOUDCOVER", "cn": "乌云盖顶", "direction": -1, "default": False, "abbr": "乌云"},
    {"id": "doji", "fn": "CDLDOJI", "cn": "十字星", "direction": 0, "default": False, "abbr": "十字"},
    {"id": "dojistar", "fn": "CDLDOJISTAR", "cn": "十字星型", "direction": 0, "default": False, "abbr": "十星"},
    {"id": "dragonflydoji", "fn": "CDLDRAGONFLYDOJI", "cn": "蜻蜓十字", "direction": 1, "default": False, "abbr": "蜻蜓"},
    {"id": "eveningdojistar", "fn": "CDLEVENINGDOJISTAR", "cn": "暮星十字", "direction": -1, "default": False, "abbr": "暮十"},
    {"id": "gapsidesidewhite", "fn": "CDLGAPSIDESIDEWHITE", "cn": "并列阳线跳空", "direction": 1, "default": False, "abbr": "并阳"},
    {"id": "gravestonedoji", "fn": "CDLGRAVESTONEDOJI", "cn": "墓碑十字", "direction": -1, "default": False, "abbr": "墓碑"},
    {"id": "harami", "fn": "CDLHARAMI", "cn": "孕线", "direction": 0, "default": False, "abbr": "孕线"},
    {"id": "haramicross", "fn": "CDLHARAMICROSS", "cn": "孕线十字", "direction": 0, "default": False, "abbr": "孕十"},
    {"id": "highwave", "fn": "CDLHIGHWAVE", "cn": "长波", "direction": 0, "default": False, "abbr": "长波"},
    {"id": "hikkake", "fn": "CDLHIKKAKE", "cn": "陷阱", "direction": 0, "default": False, "abbr": "陷阱"},
    {"id": "hikkakemod", "fn": "CDLHIKKAKEMOD", "cn": "修正陷阱", "direction": 0, "default": False, "abbr": "修陷"},
    {"id": "homingpigeon", "fn": "CDLHOMINGPIGEON", "cn": "家鸽", "direction": 1, "default": False, "abbr": "家鸽"},
    {"id": "identical3crows", "fn": "CDLIDENTICAL3CROWS", "cn": "相同三鸦", "direction": -1, "default": False, "abbr": "同鸦"},
    {"id": "inneck", "fn": "CDLINNECK", "cn": "颈内线", "direction": -1, "default": False, "abbr": "颈内"},
    {"id": "invertedhammer", "fn": "CDLINVERTEDHAMMER", "cn": "倒锤子", "direction": 1, "default": False, "abbr": "倒锤"},
    {"id": "kicking", "fn": "CDLKICKING", "cn": "反冲", "direction": 0, "default": False, "abbr": "反冲"},
    {"id": "kickingbylength", "fn": "CDLKICKINGBYLENGTH", "cn": "长反冲", "direction": 0, "default": False, "abbr": "长反"},
    {"id": "ladderbottom", "fn": "CDLLADDERBOTTOM", "cn": "梯底", "direction": 1, "default": False, "abbr": "梯底"},
    {"id": "longleggeddoji", "fn": "CDLLONGLEGGEDDOJI", "cn": "长脚十字", "direction": 0, "default": False, "abbr": "长十"},
    {"id": "longline", "fn": "CDLLONGLINE", "cn": "长线", "direction": 0, "default": False, "abbr": "长线"},
    {"id": "marubozu", "fn": "CDLMARUBOZU", "cn": "秃头秃脚", "direction": 0, "default": False, "abbr": "秃头"},
    {"id": "matchinglow", "fn": "CDLMATCHINGLOW", "cn": "相同低价", "direction": 1, "default": False, "abbr": "同低"},
    {"id": "mathold", "fn": "CDLMATHOLD", "cn": "铺垫", "direction": 1, "default": False, "abbr": "铺垫"},
    {"id": "morningdojistar", "fn": "CDLMORNINGDOJISTAR", "cn": "晨星十字", "direction": 1, "default": False, "abbr": "晨十"},
    {"id": "onneck", "fn": "CDLONNECK", "cn": "颈上线", "direction": -1, "default": False, "abbr": "颈上"},
    {"id": "piercing", "fn": "CDLPIERCING", "cn": "刺透", "direction": 1, "default": False, "abbr": "刺透"},
    {"id": "rickshawman", "fn": "CDLRICKSHAWMAN", "cn": "黄包车夫", "direction": 0, "default": False, "abbr": "车夫"},
    {"id": "risefall3methods", "fn": "CDLRISEFALL3METHODS", "cn": "升降三法", "direction": 0, "default": False, "abbr": "三法"},
    {"id": "separatinglines", "fn": "CDLSEPARATINGLINES", "cn": "分离线", "direction": 0, "default": False, "abbr": "分离"},
    {"id": "shortline", "fn": "CDLSHORTLINE", "cn": "短线", "direction": 0, "default": False, "abbr": "短线"},
    {"id": "spinningtop", "fn": "CDLSPINNINGTOP", "cn": "纺锤线", "direction": 0, "default": False, "abbr": "纺锤"},
    {"id": "stalledpattern", "fn": "CDLSTALLEDPATTERN", "cn": "停顿形态", "direction": -1, "default": False, "abbr": "停顿"},
    {"id": "sticksandwich", "fn": "CDLSTICKSANDWICH", "cn": "三明治", "direction": 1, "default": False, "abbr": "三明"},
    {"id": "takuri", "fn": "CDLTAKURI", "cn": "探底针", "direction": 1, "default": False, "abbr": "探底"},
    {"id": "tasukiugap", "fn": "CDLTASUKIGAP", "cn": "跳空并列", "direction": 0, "default": False, "abbr": "跳并"},
    {"id": "thrusting", "fn": "CDLTHRUSTING", "cn": "插入线", "direction": -1, "default": False, "abbr": "插入"},
    {"id": "tristar", "fn": "CDLTRISTAR", "cn": "三星", "direction": 0, "default": False, "abbr": "三星"},
    {"id": "unique3river", "fn": "CDLUNIQUE3RIVER", "cn": "独特三河", "direction": 1, "default": False, "abbr": "三河"},
    {"id": "upsidegap2crows", "fn": "CDLUPSIDEGAP2CROWS", "cn": "跳空两鸦", "direction": -1, "default": False, "abbr": "跳鸦"},
    {"id": "xsidegap3methods", "fn": "CDLXSIDEGAP3METHODS", "cn": "跳空三法", "direction": 0, "default": False, "abbr": "跳三"},
]

BY_ID: Dict[str, Dict] = {p["id"]: p for p in CATALOG}
BY_FN: Dict[str, Dict] = {p["fn"]: p for p in CATALOG}
DEFAULT_SET = [p["id"] for p in CATALOG if p["default"]]


def all_ids() -> List[str]:
    return [p["id"] for p in CATALOG]


def resolve_set(name: str = "core") -> List[str]:
    """set=core → 默认 8 种；set=all → 全 61 种；其它按逗号分隔的 id 解析（未知 id 忽略）。"""
    if not name or name == "core":
        return list(DEFAULT_SET)
    if name == "all":
        return all_ids()
    out = []
    for token in str(name).split(","):
        token = token.strip().lower()
        if token and token in BY_ID:
            out.append(token)
    return out or list(DEFAULT_SET)


def public_catalog() -> List[Dict]:
    """对外目录（不含内部字段，字段名对齐前端）。"""
    return [
        {
            "id": p["id"],
            "cn": p["cn"],
            "direction": p["direction"],
            "default": p["default"],
            "abbr": p["abbr"],
        }
        for p in CATALOG
    ]
