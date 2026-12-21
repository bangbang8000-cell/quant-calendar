#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V5.0 T-5.0.7: 告警分级与飞书送达 (reliability/alerts.py)

统一告警模型: 分级 (info/warning/critical) + 送达入口 (飞书, 复用 feishu_push) + 防抖去重。
- grade_health_cycle(cycle): 健康巡检/自愈 cycle → 分级告警列表 (空 = 无需告警)
- send_alert(...): 分级告警 → 飞书, 冷却期去重, best-effort 永不抛异常
- dispatch_health_cycle(cycle, detail): 一键: 巡检 → 分级 → 送达 (调度器 health_check 用)

设计原则: 告警宁可少发不轰炸; 送达失败不阻断业务链路。
"""
import logging
import os
import threading
import uuid
from datetime import datetime

logger = logging.getLogger(__name__)

ALERT_LEVELS = ("info", "warning", "critical")
_LEVEL_RANK = {"info": 0, "warning": 1, "critical": 2}
_LEVEL_ICON = {"info": "ℹ️", "warning": "⚠️", "critical": "🚨"}

# 防抖: (source,title) -> 上次发送时间戳 (epoch 秒)
_last_sent = {}
_last_sent_lock = threading.Lock()
DEFAULT_COOLDOWN_SECONDS = 3600  # 同源同标题 1 小时内不重复告警
ZOMBIE_CRITICAL_STREAK = 3  # FR-750-O02: 连续 N 轮 resolved=0 升级 critical

# FR-755-O01: 告警通道自身故障判定 (持续“分级>0 且送达=0”)
# 24h 或 连续 N 轮 任一满足 → 视为告警系统故障并升级事件 (阈值登记于 DEV-HANDOVER §11.5)
ALERT_CHANNEL_FAILURE_SECONDS = 24 * 3600
ALERT_CHANNEL_FAILURE_ROUNDS = 3
_channel_lock = threading.Lock()


def level_rank(level: str) -> int:
    return _LEVEL_RANK.get(level, 1)


def _resolve_webhook() -> str:
    """FR-750-O01 唯一适配器: 环境变量为事实源, 兼容文件为回退。

    两个配置载体只在本函数读取; 返回值已 strip, 空串代表"通道未配置"。
    任一载体读取异常按未配置处理, 由调用方 fail-loud 记 WARNING。
    """
    hook = ""
    try:
        from config import settings
        hook = (getattr(settings, "FEISHU_WEBHOOK_URL", "") or "").strip()
    except Exception as e:
        logger.warning("[alerts] 读取飞书环境变量配置失败: %s", e)
    if hook:
        return hook
    try:
        import json
        from paths import DATA_DIR
        cfg_path = os.path.join(DATA_DIR, "feishu_config.json")
        if os.path.exists(cfg_path):
            with open(cfg_path, "r", encoding="utf-8") as f:
                hook = (json.load(f).get("webhook_url") or "").strip()
    except Exception as e:
        logger.warning("[alerts] 读取飞书兼容配置失败: %s", e)
    return hook or ""


def _load_webhook() -> str:
    """历史入口: 转调统一适配器 (保留供既有调用方/测试注入)。"""
    return _resolve_webhook()


def reset_cooldown() -> None:
    """清空冷却窗口 (测试隔离 / 运维排查用; 不影响生产默认行为)。"""
    with _last_sent_lock:
        _last_sent.clear()


# ─── FR-755-O01: 巡检 cycle_id 关联 + 告警通道自身可观测 ───

def new_cycle_id(prefix: str = "cyc") -> str:
    """为一轮健康巡检生成关联 id (贯穿 findings→heal→alert→delivery 日志)。"""
    return f"{prefix}-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"


def _channel_state_file() -> str:
    import paths
    return os.path.join(paths.DATA_DIR, "alert_channel_state.json")


def _load_channel_state() -> dict:
    p = _channel_state_file()
    if not os.path.exists(p):
        return {}
    try:
        import json
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception as e:
        logger.warning("[alerts] 告警通道状态读取失败, 按空处理: %s", e)
        return {}


def _save_channel_state(state: dict) -> None:
    import json
    p = _channel_state_file()
    tmp = p + ".tmp"
    with _channel_lock:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        os.replace(tmp, p)


def reset_channel_state() -> None:
    """清空告警通道故障观测状态 (测试隔离 / 运维排查用)。"""
    p = _channel_state_file()
    try:
        if os.path.exists(p):
            os.remove(p)
    except Exception as e:
        logger.warning("[alerts] 告警通道状态清理失败: %s", e)


def channel_state() -> dict:
    """只读返回当前告警通道观测状态快照。"""
    return dict(_load_channel_state())


def _now_ts(now) -> float:
    if now is None:
        return datetime.now().timestamp()
    if isinstance(now, (int, float)):
        return float(now)
    return now.timestamp()


def _record_channel_result(graded: int, sent: int, cycle_id: str, now=None) -> dict:
    """记录本轮「分级/送达」结果, 持续“分级>0 且送达=0”判定告警通道故障。

    返回 {"fault": bool, "event": dict|None}。状态落 DATA_DIR/alert_channel_state.json。
    """
    state = _load_channel_state()
    ts = _now_ts(now)
    event = None
    if graded > 0 and sent > 0:
        # 通道恢复: 清空零送达窗口与已报标记
        state["zero_since"] = None
        state["zero_rounds"] = 0
        state["fault_reported"] = False
    elif graded > 0 and sent == 0:
        if not state.get("zero_since"):
            state["zero_since"] = ts
        state["zero_rounds"] = int(state.get("zero_rounds") or 0) + 1
        elapsed = ts - float(state["zero_since"])
        triggered = (state["zero_rounds"] >= ALERT_CHANNEL_FAILURE_ROUNDS
                     or elapsed >= ALERT_CHANNEL_FAILURE_SECONDS)
        if triggered and not state.get("fault_reported"):
            state["fault_reported"] = True
            event = {
                "cycle_id": cycle_id,
                "graded": graded,
                "zero_rounds": state["zero_rounds"],
                "elapsed_seconds": round(elapsed, 1),
                "ts": ts,
            }
    _save_channel_state(state)
    return {"fault": event is not None, "event": event}


def _emit_channel_fault(event: dict) -> None:
    """告警通道自身故障: 升级 CRITICAL 日志 + 落 event_delivery_log (可查)。"""
    cid = event["cycle_id"]
    hours = event["elapsed_seconds"] / 3600.0
    logger.critical(
        "[alerts] 告警通道故障 (cycle_id=%s): 连续 %d 轮 / %.1f 小时, 分级告警 %d 条全部未送达",
        cid, event["zero_rounds"], hours, event["graded"])
    try:
        import events
        events.log_system_notice(
            title=f"告警通道故障 (cycle_id={cid})",
            content=(f"连续 {event['zero_rounds']} 轮 / {hours:.1f} 小时无成功送达; "
                     f"分级告警 {event['graded']} 条; 请检查 webhook 配置与网络"),
            ok=False, channel="alert_channel_fault")
    except Exception as e:
        logger.warning("[alerts] 告警通道故障事件落库失败: %s", e)


def make_alert(level: str, source: str, title: str, message: str = "") -> dict:
    """构造一条规范化告警记录。"""
    return {
        "level": level if level in ALERT_LEVELS else "warning",
        "source": source,
        "title": title,
        "message": message or "",
        "ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def grade_health_cycle(cycle: dict) -> list:
    """把一次健康巡检/自愈 cycle 转成分级告警列表 (空列表 = 无需告警)。

    - db_schema / inspection_error 级别 error → critical
    - stale_asset / no_data → warning
    - still_affected (自愈未解决) → warning; 连续 N 轮未解决 → critical
    - 有自愈动作成功执行 → info (低噪音, 告知已自动恢复)
    """
    out = []
    cycle = cycle or {}
    for f in cycle.get("findings") or []:
        kind = f.get("kind")
        sev = f.get("severity")
        detail = f.get("detail") or ""
        asset = f.get("asset_id") or ""
        if sev == "error" and kind in ("db_schema", "inspection_error"):
            out.append(make_alert("critical", "health", "数据库/巡检异常",
                                  f"{detail} (kind={kind})"))
        elif kind == "stale_asset":
            out.append(make_alert("warning", "health", f"数据资产过期 {asset}".strip(),
                                  detail))
        elif kind == "no_data":
            out.append(make_alert("warning", "health", "数据为空", detail))
    still = cycle.get("still_affected") or []
    if still:
        # FR-750-O02: still 作为独立告警对象, 带资产名/责任管道/期望补齐时间/失败原因;
        # 连续 N 轮 resolved=0 由 warning 升级 critical。
        detail_by_id = {d.get("asset_id"): d for d in (cycle.get("still_details") or [])}
        name_by_id = {}
        for f in (cycle.get("findings") or []):
            if f.get("asset_id"):
                name_by_id[f["asset_id"]] = f.get("name") or f["asset_id"]
        for d in (cycle.get("still_details") or []):
            if d.get("asset_id"):
                name_by_id[d["asset_id"]] = (d.get("name") or
                                             name_by_id.get(d["asset_id"], d["asset_id"]))
        labels = [name_by_id.get(a, a) for a in still]
        streaks = cycle.get("unresolved_streak") or {}
        max_streak = max([int(streaks.get(a) or 0) for a in still] or [0])
        level = "critical" if max_streak >= ZOMBIE_CRITICAL_STREAK else "warning"
        lines = []
        for a, label in zip(still, labels):
            d = detail_by_id.get(a) or {}
            lines.append(
                f"{label}({a}): 最近数据 {d.get('latest_date') or '未知'}, "
                f"期望补齐 {d.get('expected_latest') or '未知'}, "
                f"责任管道 {d.get('pipeline') or '未标注'}, "
                f"原因 {d.get('reason') or '自愈后复检仍异常'}")
        title = f"自愈未解决资产: {', '.join(labels)}"
        if level == "critical":
            title += f" (连续 {max_streak} 轮未解决)"
        out.append(make_alert(level, "health", title, "; ".join(lines)))
    if (cycle.get("heal_applied") or cycle.get("applied")):
        applied = cycle.get("applied") or []
        out.append(make_alert("info", "health", "自愈已执行",
                              ", ".join(applied) if applied else "自动修复动作已执行"))
    return out


def _recently_sent(key: str, cooldown_seconds: int) -> bool:
    """判断 key 是否在冷却期内 (线程安全)。"""
    now = datetime.now().timestamp()
    with _last_sent_lock:
        last = _last_sent.get(key)
        if last is not None and (now - last) < cooldown_seconds:
            return True
        _last_sent[key] = now
        return False


def send_alert(level: str, source: str, title: str, message: str = "",
               webhook: str = None, cooldown_seconds: int = DEFAULT_COOLDOWN_SECONDS,
               cycle_id: str = "") -> bool:
    """分级告警 → 飞书 (复用 feishu_push.FeishuPusher)。best-effort 永不抛异常。

    返回 True = 已发送; False = 跳过 (未配置 webhook / 冷却期内去重 / 发送失败)。
    FR-755-O01: cycle_id 透传到日志/落库, 供同轮巡检 grep 关联。
    """
    try:
        if webhook is None:
            webhook = _load_webhook()
        if not webhook:
            # FR-750-O01 判据④: 空配置必须 fail-loud, 不再静默跳过
            logger.warning("[alerts] 告警通道未配置 (cycle_id=%s): %s|%s 未送达",
                           cycle_id or "-", source, title)
            return False
        key = f"{source}|{title}"
        if _recently_sent(key, cooldown_seconds):
            return False
        icon = _LEVEL_ICON.get(level, "⚠️")
        text = (
            f"{icon} 量化选股日历告警 [{level.upper()}]\n"
            f"来源: {source}\n标题: {title}\n"
            f"{message}\n时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        ).strip()
        from feishu_push import FeishuPusher
        ok = FeishuPusher(webhook).send_text(text)
        if not ok:
            logger.warning("[alerts] 飞书发送返回失败 (cycle_id=%s): %s | %s",
                           cycle_id or "-", source, title)
        if ok:
            # FR-750-O01 判据③: 复用既有 event_delivery_log, /api/alerts/history 同源可查
            try:
                import events
                content = f"{message} [cycle_id={cycle_id}]" if cycle_id else message
                events.log_system_notice(title=title, content=content, ok=True,
                                         channel="feishu_alert")
            except Exception as e:  # 落库失败不影响送达判定
                logger.warning("[alerts] 送达记录落库失败: %s", e)
        return bool(ok)
    except Exception as e:
        logger.error("告警发送失败 [%s/%s]: %s", source, title, e)
        return False


def dispatch_health_cycle(cycle: dict, detail: str = "", now=None,
                          cycle_id: str = None) -> int:
    """调度器健康检查入口: 巡检 → 分级 → 送达。返回已发送条数 (0 = 无需/失败)。

    FR-755-O01:
    - 本轮日志统一带 cycle_id (缺省取 cycle["cycle_id"], 否则新建), 可 grep 关联;
    - 持续“分级>0 且送达=0” (24h 或 连续 N 轮) → 触发「告警通道故障」事件并升级 critical。
    """
    alerts = grade_health_cycle(cycle)
    if not alerts:
        return 0
    cycle_id = cycle_id or (cycle or {}).get("cycle_id") or new_cycle_id()
    if not _load_webhook():
        # FR-750-O01 判据④: 出口断了要自己报警, 不再把"送达 0 条"记成 INFO
        logger.warning("[alerts] 告警通道未配置 (cycle_id=%s): 本轮 %d 条告警未送达 (%s)",
                       cycle_id, len(alerts), detail)
        res = _record_channel_result(len(alerts), 0, cycle_id, now=now)
        if res["fault"]:
            _emit_channel_fault(res["event"])
        return 0
    sent = 0
    for a in alerts:
        if send_alert(a["level"], a["source"], a["title"], a["message"],
                      cycle_id=cycle_id):
            sent += 1
    if sent:
        logger.info("[alerts] 健康巡检告警 (cycle_id=%s): 分级 %d 条, 送达 %d 条 (%s)",
                    cycle_id, len(alerts), sent, detail)
    else:
        logger.warning("[alerts] 告警已分级但无成功送达 (cycle_id=%s; 冷却去重或通道失败): "
                       "分级 %d 条 (%s)", cycle_id, len(alerts), detail)
    res = _record_channel_result(len(alerts), sent, cycle_id, now=now)
    if res["fault"]:
        _emit_channel_fault(res["event"])
    return sent
