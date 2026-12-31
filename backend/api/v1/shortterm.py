#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V5.2.0 (T-5.2.08): 短线复盘 API (/api/shortterm)

- GET  /api/shortterm/latest-session : 最近已收盘交易日
- GET  /api/shortterm/pools?date=    : 三池 + 连板梯队 (store 优先, 实时兜底并入库)
- GET  /api/shortterm/lhb?date=      : 龙虎榜
- GET  /api/shortterm/sector-flow?   : 板块资金流(实时口径)
- GET  /api/shortterm/dates          : 已抓取日期列表
- POST /api/shortterm/capture?date=  : 抓取三池+龙虎榜+昨日涨停表现入库(调度/手动)
- V5.2.1:
- GET  /api/shortterm/emotion?date=        : 派生情绪指标(赚钱效应/晋级率/连板溢价/情绪周期)
- GET  /api/shortterm/market-facts?date=   : 市场事实(封板质量/亏钱效应/反馈矩阵/题材结构)
- GET  /api/shortterm/verification?date=   : 明日验证条件(三态核验+基准发生率)
- GET  /api/shortterm/weekly?end=          : 近5日热度 + 龙头谱系
- GET  /api/shortterm/overview?date=       : 复盘看板聚合(硬指标卡+事实+验证条件)

数据诚实性: 失败字段为 None(前端标不可用), 空池是合法结果(空数组)。
"""
import logging
from typing import Optional

from fastapi import APIRouter, Depends
from .threading_bridge import run_in_thread

from auth import get_current_active_user, get_current_user
from shortterm import fetchers, ladder, lhb, sector_flow, store
from shortterm import emotion_metrics, market_facts, verification, weekly
from shortterm import analysts, archive, backtest, intraday, reflection, synthesizer
from shortterm.trade_calendar import latest_session, is_settled, is_trade_day, last_trade_dates

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/shortterm", tags=["短线复盘"])


#: v6.8.0 (B2.1/D4): 池响应需带出的口径元数据（前端家数与徽标必须同源）
_POOL_META_KEYS = ('source', 'include_st', 'stats', 'quality', 'note')


def _load_or_fetch(date: str, pool_type: str, fetch_fn):
    """store 优先; 无则实时抓取并入库。

    返回 (rows|None, meta)。meta 携带 source/include_st/stats，供前端角标与家数同源展示；
    失败时 rows=None 且 meta.reason 说明原因（不静默当"暂无数据"）。
    """
    cached = store.load_pool(date, pool_type)
    # v6.8.0-fix: **空列表不信任**——历史上有把"取数失败"写成 [] 入库的情况，
    # 若继续用缓存会把真实数据永久挡在门外（线上实测：zt/dt 显示 0 家）。
    if cached:
        meta = {'source': 'store'}
        if any('is_st' in r for r in cached):
            meta['include_st'] = True  # 合并后的行带 is_st，可据此还原口径
        return cached, meta
    out = fetch_fn(date)
    if out.get('available'):
        store.save_pool(date, pool_type, out['rows'])
        meta = {k: out.get(k) for k in _POOL_META_KEYS if k in out}
        meta.setdefault('source', out.get('source') or 'unknown')
        return out['rows'], meta
    return None, {'available': False, 'reason': out.get('reason')}


@router.get("/latest-session")
@run_in_thread
def get_latest_session(user: Optional[dict] = Depends(get_current_user)):
    return {'success': True, 'date': latest_session()}


@router.get("/pools")
@run_in_thread
def get_pools(date: str = None, user: Optional[dict] = Depends(get_current_user)):
    d = date or latest_session()
    # v6.8.0 (B2.1): 落库路径同样以 Fuyao 为优先源（缺 Key/收费退场时自动回退本地）
    zt, zt_meta = _load_or_fetch(d, 'zt', lambda x: fetchers.fetch_zt_pool(x, prefer='fuyao'))
    zb, zb_meta = _load_or_fetch(d, 'zb', lambda x: fetchers.fetch_zb_pool(x, prefer='fuyao'))
    dt, dt_meta = _load_or_fetch(d, 'dt', lambda x: fetchers.fetch_dt_pool(x, prefer='fuyao'))
    return {'success': True, 'date': d, 'settled': is_settled(d),
            'zt': zt, 'zb': zb, 'dt': dt,
            'ladder': ladder.ladder_gap(zt or []),
            'meta': {'zt': zt_meta, 'zb': zb_meta, 'dt': dt_meta}}


@router.get("/lhb")
@run_in_thread
def get_lhb(date: str = None, user: Optional[dict] = Depends(get_current_user)):
    """龙虎榜明细。

    V6.5 (PRD-6.5 F2): 透出 available/reason — 数据源降级时前端可见原因,
    不再静默转 None 当「暂无数据」。
    """
    d = date or latest_session()
    cached = store.load_pool(d, 'lhb')
    if cached:  # 空列表不信任（同 _load_or_fetch 的理由）
        return {'success': True, 'date': d, 'settled': is_settled(d),
                'rows': cached, 'available': True, 'reason': None}
    out = lhb.fetch_lhb(d, d)
    return {'success': True, 'date': d, 'settled': is_settled(d),
            'rows': out['rows'] if out.get('available') else None,
            'available': bool(out.get('available')),
            'reason': out.get('reason')}


@router.get("/sector-flow")
@run_in_thread
def get_sector_flow(indicator: str = '今日', sector_type: str = '行业资金流',
                          user: Optional[dict] = Depends(get_current_user)):
    """板块资金流。V5.2.3: 先读 store 缓存(今日 10min / 5日10日 1h 新鲜度), 命中则秒开;
    未命中才实时抓(东财→同花顺兜底)并落盘。

    v7.19 (FR-5) 错误分级 —— error_code ∈ ok|cache|stale|data_unavailable|server_error：
    缓存命中 = cache；实时成功 = ok；实时失败但有历史快照 = stale（带 captured_at，
    前端展示「数据源暂不可用，展示截至 X 的快照」）；无快照 = data_unavailable；
    抓取层意外抛错 = server_error。前端按 error_code 分级文案，不再统一「服务器出错」。
    """
    import time
    _FRESH = {'今日': 600, '5日': 3600, '10日': 3600}
    cached = store.latest_sector_flow(sector_type, indicator)
    age = None
    if cached and cached.get('captured_at'):
        try:
            age = time.time() - time.mktime(time.strptime(cached['captured_at'][:19], '%Y-%m-%dT%H:%M:%S'))
        except Exception:  # noqa: BLE001 — 时间解析失败走实时
            age = None
    if cached and age is not None and age < _FRESH.get(indicator, 600):
        return {'success': True, 'available': True, 'error_code': 'cache',
                'source': 'cache', 'captured_at': cached.get('captured_at'),
                'indicator': indicator, 'sector_type': sector_type,
                'rows': cached.get('rows') or []}
    try:
        out = sector_flow.fetch_sector_flow(indicator, sector_type)
    except Exception as exc:  # noqa: BLE001 — 只有真正的服务端异常才归 server_error
        out = {'available': False, 'error_code': 'server_error', 'reason': str(exc)}
    if out.get('available'):
        store.save_sector_flow(sector_type, indicator, out['rows'])
        return {'success': True, **out}
    if cached and (cached.get('rows') or []):
        return {'success': True, 'available': True, 'error_code': 'stale',
                'source': 'snapshot', 'captured_at': cached.get('captured_at'),
                'indicator': indicator, 'sector_type': sector_type,
                'rows': cached.get('rows') or [],
                'reason': out.get('reason'), 'tried': out.get('tried')}
    return {'success': True, **out}


@router.get("/sector-flow/health")
async def get_sector_flow_health(user: Optional[dict] = Depends(get_current_user)):
    """v7.19 (FR-5.4): 板块资金数据源健康度（最近成功时间 + 连续失败；≥3 次 degraded）"""
    return {'success': True, **sector_flow.get_health()}


@router.get("/dates")
async def get_dates(user: Optional[dict] = Depends(get_current_user)):
    return {'success': True, 'dates': store.list_dates()}


@router.get("/dates/summary")
@run_in_thread
def get_dates_summary(limit: int = 15,
                            user: Optional[dict] = Depends(get_current_user)):
    """V5.15 (F7): 近 N 个已抓取交易日核心指标摘要 — 供复盘左列表对比选择。

    每行复用 _cached_bundle (TTL 缓存) 提取 赚钱效应均值 / 情绪读数 / 涨停家数;
    单日异常降级为 None, 不拖垮整体。

    v7.39 (FR-7.39-09): 列表级缓存 5 分钟（键含限值与最新日期），
    抓取/生成复盘后主动失效；响应新增 cached 标识。
    """
    import ttl_cache

    dates = (store.list_dates() or [])[:max(1, min(limit, 60))]
    cache_key = 'dates_summary|%d|%s' % (limit, dates[0] if dates else '')
    hit = ttl_cache.get(cache_key)
    if hit is not None:
        return {'success': True, 'dates': hit, 'cached': True}

    out = []
    degraded = False
    for d in dates:
        try:
            bundle = _cached_bundle(d)
            me = bundle.get('money_effect') or {}
            sc = bundle.get('sentiment_cycle') or {}
            zt = store.load_pool(d, 'zt') or []
            out.append({
                'date': d,
                'money_effect': me.get('median'),
                'emotion_score': sc.get('current_score') if sc.get('available') else None,
                'emotion_rising': sc.get('rising') if sc.get('available') else None,
                'zt_count': len(zt),
            })
        except Exception as ex:  # noqa: BLE001 — 单日异常降级
            degraded = True
            logger.warning('dates/summary %s 摘要失败: %s', d, ex)
            out.append({'date': d, 'money_effect': None, 'emotion_score': None,
                        'emotion_rising': None, 'zt_count': None})
    if not degraded:
        ttl_cache.put(cache_key, out, 300)
    return {'success': True, 'dates': out, 'cached': False}


@router.post("/capture")
@run_in_thread
def capture(date: str = None, user: dict = Depends(get_current_active_user)):
    """抓取三池 + 龙虎榜 + 昨日涨停表现(定稿记录)并入库(调度/手动触发)"""
    d = date or latest_session()
    results = {}
    for pool_type, fn in [('zt', fetchers.fetch_zt_pool),
                          ('zb', fetchers.fetch_zb_pool),
                          ('dt', fetchers.fetch_dt_pool),
                          ('lhb', lambda x: lhb.fetch_lhb(x, x)),
                          ('prev_zt', emotion_metrics.fetch_prev_pool)]:
        out = fn(d)
        if out.get('available'):
            store.save_pool(d, pool_type, out['rows'])
            results[pool_type] = len(out['rows'])
        else:
            results[pool_type] = None
    # v7.39 (FR-7.39-09): 新抓取可能改变涨停家数/最新日期 → 失效列表缓存
    import ttl_cache
    ttl_cache.invalidate('dates_summary')
    return {'success': True, 'date': d, 'captured': results}


# ---------- V5.2.1: 派生情绪指标与盘面 ----------

def _baselines_from_history(date: str, days: int = 10) -> dict:
    """从缓存池子算近 N 日各指标历史(不现抓网络), 供验证条件基准。

    仅用缓存数据; 某指标无历史 → threshold None → 数据不足(不算判错)。
    """
    from statistics import median as _median
    dates = last_trade_dates(days, date) or []
    hist = {'limit_up_count': [], 'highest_board': [], 'broken_rate': [],
            'limit_down_count': [], 'promotion_1to2': [], 'money_median': []}
    for d in dates:
        zt = store.load_pool(d, 'zt')
        zb = store.load_pool(d, 'zb')
        dt = store.load_pool(d, 'dt')
        if zt is not None:
            hist['limit_up_count'].append(len(zt))
            boards = [r['boards'] for r in zt if r.get('boards') is not None]
            hist['highest_board'].append(max(boards) if boards else 0)
            zb_n = len(zb) if zb is not None else 0
            denom = len(zt) + zb_n
            hist['broken_rate'].append(round(zb_n / denom, 3) if denom else None)
        if dt is not None:
            hist['limit_down_count'].append(len(dt))
        prev = store.load_pool(emotion_metrics.prev_trade_date(d), 'zt')
        if zt is not None and prev is not None:
            today_codes = {r['ts_code'] for r in zt}
            bucket = [r['ts_code'] in today_codes for r in prev if r.get('boards') == 1]
            if bucket:
                hist['promotion_1to2'].append(round(sum(bucket) / len(bucket), 3))
        pv = store.load_pool(d, 'prev_zt')
        if pv:
            vals = [r['ret'] for r in pv if r.get('ret') is not None]
            if vals:
                hist['money_median'].append(round(_median(vals), 2))
    out = {}
    for k, vals in hist.items():
        if not vals:
            out[k] = {'threshold': None, 'base_rate': None, 'sample': 0}
        else:
            direction = '<=' if k in ('broken_rate', 'limit_down_count') else '>='
            out[k] = verification.direction_baseline(
                [{'v': v} for v in vals if v is not None], 'v', direction)
    return out


@router.get("/emotion")
@run_in_thread
def get_emotion(date: str = None, user: Optional[dict] = Depends(get_current_user)):
    d = date or latest_session()
    metrics = emotion_metrics.build_metrics(d)
    zt = store.load_pool(d, 'zt')
    metrics['ladder'] = ladder.ladder_gap(zt or [])
    return {'success': True, **metrics}


@router.get("/market-facts")
@run_in_thread
def get_market_facts(date: str = None, user: Optional[dict] = Depends(get_current_user)):
    d = date or latest_session()
    return {'success': True, **market_facts.build_facts(d)}


def _parse_custom(custom: str):
    """用户自设条件: '{"limit_up_count":70}' → dict; 非法 → None(忽略)"""
    if not custom:
        return None
    try:
        import json
        obj = json.loads(custom)
        return obj if isinstance(obj, dict) else None
    except Exception:  # noqa: BLE001
        return None


def _build_conditions(date: str, custom: str = None) -> list:
    """生成验证条件(用户自设覆盖基线阈值) + 落盘供次日核验。"""
    bundle = _overview_bundle(date)
    baselines = _baselines_from_history(date)
    overrides = _parse_custom(custom)
    if overrides:
        for k, v in overrides.items():
            if isinstance(v, (int, float)):
                baselines[k] = {**baselines.get(k, {}), 'threshold': v}
    conds = verification.build_conditions(bundle, baselines)
    store.save_pool(date, 'conditions', conds)
    return conds


@router.get("/verification")
@run_in_thread
def get_verification(date: str = None, custom: str = None,
                           user: Optional[dict] = Depends(get_current_user)):
    d = date or latest_session()
    conds = _build_conditions(d, custom)
    return {'success': True, 'date': d,
            'conditions': conds, 'summary': verification.summarize(conds)}


@router.get("/verification/history")
@run_in_thread
def get_verification_history(date: str = None,
                                   user: dict = Depends(get_current_active_user)):
    """读取某日已落盘的验证条件(供次日核验回看)"""
    d = date or latest_session()
    conds = store.load_pool(d, 'conditions') or []
    return {'success': True, 'date': d, 'conditions': conds}


@router.get("/verification/verify")
@run_in_thread
def verify_conditions(source_date: str = None, target_date: str = None,
                            user: dict = Depends(get_current_active_user)):
    """V5.2.4 (T-5.2.44): 次日核验 — 用 source 日落盘条件阈值, 对 target 日实际值三态核验。

    结果落盘 source 日 reflection(记分板累计)。数据不足=None 不算判错。
    """
    src = source_date or latest_session()
    tgt = target_date or latest_session()
    conds = store.load_pool(src, 'conditions') or []
    if not conds:
        return {'success': True, 'source_date': src, 'target_date': tgt,
                'verified': [], 'summary': {'total': 0, 'hit': 0, 'miss': 0, 'unknown': 0}}
    bundle = _cached_bundle(tgt)
    results = []
    for c in conds:
        cur = verification.metric_value(bundle, c['key'])
        verdict = verification._direction(c.get('direction', '>='), cur, c.get('threshold'))
        results.append({**c, 'current': cur, 'verdict': verdict})
    summary = verification.summarize(results)
    # 记分板: 落盘到 source 日(该日预测在 target 日的核验结果)
    reflection.save_reflection(src, {'source_date': src, 'target_date': tgt,
                                     'verified': results, 'summary': summary})
    return {'success': True, 'source_date': src, 'target_date': tgt,
            'verified': results, 'summary': summary}


@router.get("/weekly")
@run_in_thread
def get_weekly(end: str = None, user: Optional[dict] = Depends(get_current_user)):
    return {'success': True, **weekly.industry_heat(end=end)}


def _overview_bundle(date: str) -> dict:
    """复盘看板聚合: 情绪指标 + 市场事实 + 梯队(供前端与验证条件共用)

    V6.5 (PRD-6.5 F1): 任一指标异常不得拖垮整体看板 — 单指标降级失败时返回
    部分 bundle + error 标记, 保证 /overview 恒 200。
    V6.9.3 (F8.3): 三部分并行构建, 首算提速 (store 读取为主, 线程安全)。
    """
    from concurrent.futures import ThreadPoolExecutor

    def _safe(fn, key, default=None):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001 — 指标级异常隔离
            logger.warning('%s 构建失败(%s): %s', key, date, e)
            return {key + '_error': str(e)[:120]} if default is None else default

    bundle = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        f_metrics = pool.submit(_safe, lambda: emotion_metrics.build_metrics(date), 'emotion', {})
        f_facts = pool.submit(_safe, lambda: market_facts.build_facts(date), 'facts', {})
        f_ladder = pool.submit(
            _safe,
            lambda: (lambda zt: {'ladder': ladder.ladder_gap(zt or [])})(store.load_pool(date, 'zt')),
            'ladder', {'ladder': {'available': False, 'reason': '计算中断'}})
        bundle = {**bundle, **f_metrics.result()}
        bundle = {**bundle, **f_facts.result()}
        bundle = {**bundle, **f_ladder.result()}
    return bundle


# V5.2.4 (T-5.2.52): /overview 服务端 TTL 缓存 — 今日 10min / 历史日 1h
_overview_cache = {}
_OVERVIEW_TTL = {'today': 600, 'hist': 3600}


def _cached_bundle(date: str, refresh: bool = False) -> dict:
    """读/写 overview bundle 缓存(数据落盘后秒开)。refresh=True 强制重算。"""
    import time
    now = time.time()
    ttl = (_OVERVIEW_TTL['today'] if str(date) == latest_session()
           else _OVERVIEW_TTL['hist'])
    hit = _overview_cache.get(str(date))
    if not refresh and hit and now - hit['ts'] < ttl:
        return hit['bundle']
    bundle = _overview_bundle(date)
    _overview_cache[str(date)] = {'ts': now, 'bundle': bundle}
    return bundle


@router.get("/overview")
@run_in_thread
def get_overview(date: str = None, custom: str = None, refresh: int = 0,
                       user: Optional[dict] = Depends(get_current_user)):
    # FR-759-D02: 60s TTL + 单飞（refresh=1 强制重算）；比 bundle 600s 更短，不延长陈旧度
    import ttl_cache
    from datetime import datetime
    d = date or latest_session()
    force = bool(refresh)
    key = ('shortterm-overview', str(d), str(custom or ''))

    def _compute():
        bundle = _cached_bundle(d, refresh=force)
        conditions = _build_conditions(d, custom)
        # V5.2.4 (T-5.2.46): 数据新鲜度状态条(已收盘/盘中/历史)
        today = datetime.now().strftime('%Y-%m-%d')
        session_status = {
            'today': today, 'is_trade_day': is_trade_day(today),
            'settled': is_settled(today), 'latest_session': latest_session(),
        }
        return {'success': True, 'date': d,
                'session_status': session_status,
                'emotion': {k: bundle[k] for k in ('money_effect', 'promotion',
                                                   'consec_premium', 'sentiment_cycle')},
                'facts': {k: bundle[k] for k in ('seal_quality', 'loss_effect',
                                                 'feedback_matrix', 'theme_structure')},
                'ladder': bundle['ladder'],
                'conditions': conditions,
                'summary': verification.summarize(conditions),
                'weekly': weekly.industry_heat(end=d)}

    if force:
        out = _compute()
        ttl_cache.put(key, out, 60)
        return out
    return ttl_cache.cached(key, 60, _compute)


# ---------- V5.2.2: AI 多视角复盘与闭环 ----------

def _build_llm_invoke():
    """生产接线: ai_eval.generate_review(多模型 fallback); 未配置 → None

    7.27.0-fix: 原实现 ``AIEvalMixin()`` 缺 ``get_enabled_models``（该方法在
    ``AIModelsMixin``，只有聚合类 AIEvaluator 才同时具备两者）→ 每次调用必
    AttributeError, 短线 5 个分析师全体降级。改用全局单例（与 chat/report 等模块同一惯例）。
    """
    try:
        from ai_evaluator import ai_evaluator as ai

        def invoke(prompt):
            text = ai.generate_review(prompt, system_prompt=None, max_tokens=1500)
            if not text:
                raise RuntimeError('AI 返回为空')
            return text
        return invoke
    except Exception as e:  # noqa: BLE001
        logger.warning('AI 未配置, 复盘生成不可用: %s', e)
        return None


def _review_bundle(date: str) -> dict:
    """分析师数据包: 情绪/事实/梯队 + 板块资金 + 龙虎榜 + 近5日热度"""
    bundle = _overview_bundle(date)
    bundle['sector_flow'] = sector_flow.fetch_sector_flow('今日', '行业资金流')
    bundle['lhb_rows'] = store.load_pool(date, 'lhb') or []
    bundle['weekly'] = weekly.industry_heat(end=date)
    return bundle


@router.post("/review")
@run_in_thread
def run_review(date: str = None, user: dict = Depends(get_current_active_user)):
    """运行多分析师 + 裁判, 产出结构化盘面研判并落盘"""
    d = date or latest_session()
    invoke = _build_llm_invoke()
    if invoke is None:
        return {'success': True, 'date': d, 'available': False,
                'reason': '[⚠️ AI 未配置, 复盘生成不可用]', 'reports': {}, 'markdown': ''}
    bundle = _review_bundle(d)
    reports = analysts.run_analysts(bundle, invoke)
    verdict = synthesizer.judge_review(reports, invoke)
    result = {'date': d, 'reports': reports, **verdict}
    store.save_pool(d, 'review', [result])
    # v7.39 (FR-7.39-09): 新复盘可能改变日期列表的可用性 → 失效列表缓存
    import ttl_cache
    ttl_cache.invalidate('dates_summary')
    return {'success': True, 'date': d, **verdict, 'reports': reports}


@router.get("/review")
@run_in_thread
def get_review(date: str = None, user: Optional[dict] = Depends(get_current_user)):
    """读取已落盘复盘; 无 → None"""
    d = date or latest_session()
    rows = store.load_pool(d, 'review')
    return {'success': True, 'date': d, 'review': rows[0] if rows else None}


@router.get("/review/dates")
@run_in_thread
def get_review_dates(user: Optional[dict] = Depends(get_current_user)):
    """复盘历史检索: 已落盘复盘日期列表"""
    dates = [d for d in store.list_dates() if store.load_pool(d, 'review')]
    return {'success': True, 'dates': dates}


@router.post("/review/chat")
@run_in_thread
def review_chat(payload: dict, user: dict = Depends(get_current_active_user)):
    """追问聊天: 基于已落盘复盘上下文回答(不脑补)"""
    d = payload.get('date') or latest_session()
    question = (payload.get('question') or '').strip()
    if not question:
        return {'success': True, 'date': d, 'answer': '请输入问题。'}
    rows = store.load_pool(d, 'review')
    if not rows:
        return {'success': True, 'date': d, 'answer': '该日尚无复盘, 请先生成。'}
    review = rows[0]
    invoke = _build_llm_invoke()
    if invoke is None:
        return {'success': True, 'date': d, 'answer': '[⚠️ AI 未配置, 追问不可用]'}
    context = (f"复盘({d}): 情绪档位={review.get('emotion_level')}\n"
               f"一句话={review.get('summary')}\n"
               f"活跃方向={review.get('active_directions')}\n"
               f"风险={review.get('risks')}")
    prompt = (f"基于下列短线复盘上下文回答用户追问, 只陈述上下文里的事实, 不脑补、不推荐个股:\n"
              f"{context}\n\n用户问题: {question}")
    try:
        answer = invoke(prompt)
        return {'success': True, 'date': d, 'answer': answer}
    except Exception as e:  # noqa: BLE001
        return {'success': True, 'date': d, 'answer': f'[⚠️ 回答失败: {type(e).__name__}]'}


@router.get("/reflection")
@run_in_thread
def get_reflection(date: str = None, user: Optional[dict] = Depends(get_current_user)):
    """反思与战绩记分板(昨日 vs 今日三路投票 + 记分)"""
    d = date or latest_session()
    out = {'success': True, 'date': d}
    prev = emotion_metrics.prev_trade_date(d)
    bundle = _overview_bundle(d)
    prev_bundle = _overview_bundle(prev) if prev else {}
    out['vote'] = reflection.vote_direction(prev_bundle, bundle)
    stored = reflection.load_reflection(d)
    out['stored'] = stored
    return out


@router.post("/intraday/snapshot")
@run_in_thread
def post_intraday_snapshot(date: str = None,
                                 user: dict = Depends(get_current_active_user)):
    """盘中核验快照: 接受判据(过点拒绝/历史不现抓) + 三池情绪快照 + 落盘"""
    from datetime import datetime
    d = date or datetime.now().strftime('%Y-%m-%d')
    ok, reason = intraday.accept_snapshot(d, is_trade_day=is_trade_day(d),
                                          today=datetime.now().strftime('%Y-%m-%d'))
    if not ok:
        return {'success': True, 'date': d, 'accepted': False, 'reason': reason}
    slot = reason.replace('快照时点 ', '')
    # V5.2.2-fix: 抓实时池子(源链 fallback), 而非读收盘 store — 盘中才有意义
    # v6.8.0 (B2.1): 三池走 Fuyao 优先 + 本地补齐（T2 周边；关掉 Fuyao 自动回退）
    zt = fetchers.fetch_zt_pool(d, prefer='fuyao')
    zb = fetchers.fetch_zb_pool(d, prefer='fuyao')
    dt = fetchers.fetch_dt_pool(d, prefer='fuyao')
    mood = intraday.snapshot_mood(zt['rows'] if zt.get('available') else None,
                                  zb['rows'] if zb.get('available') else None,
                                  dt['rows'] if dt.get('available') else None)
    mood['pools_available'] = {'zt': zt.get('available'), 'zb': zb.get('available'),
                               'dt': dt.get('available')}
    store.save_pool(d, 'intraday_' + slot, [mood])   # 落盘供回看
    return {'success': True, 'date': d, 'accepted': True, 'slot': slot, **mood}


@router.get("/intraday")
@run_in_thread
def get_intraday(date: str = None, user: Optional[dict] = Depends(get_current_user)):
    """某日已采集的盘中快照列表(按时点排序)"""
    from datetime import datetime
    d = date or datetime.now().strftime('%Y-%m-%d')
    snapshots = []
    for slot in intraday.SNAPSHOT_TIMES:
        rows = store.load_pool(d, 'intraday_' + slot)
        if rows and rows[0]:
            snapshots.append({'slot': slot, **rows[0]})
    return {'success': True, 'date': d, 'snapshots': snapshots}


@router.get("/backtest")
@run_in_thread
def get_backtest(date: str = None, user: dict = Depends(get_current_active_user)):
    """涨停样本统计(分情绪环境, 窗口 20/30/60/90)"""
    d = date or latest_session()
    return {'success': True, **backtest.sample_stats(d)}


@router.get("/drift")
@run_in_thread
def get_drift(date: str = None, user: dict = Depends(get_current_active_user)):
    """结构漂移(近10天 vs 前20天 中位数)"""
    d = date or latest_session()
    return {'success': True, **archive.detect_structure_drift(d)}
