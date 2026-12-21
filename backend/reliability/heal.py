#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V5.0 T-5.0.2: 健康巡检 + 自愈动作注册表 (reliability/heal.py)

- 巡检 inspect(): 基于 freshness.status_summary 找出过期/缺失资产 + db schema + 解析器可用数据
- 自愈 heal(): 只对 stale_policy='heal' 的资产按 ASSET_HEAL_PLAN 应用幂等动作 (每轮每动作只执行一次)
- 循环 run_cycle(): 巡检 → 自愈 → 复检(是否解决) → 记录时间线 heal_history.json (供 T-5.0.6 面板)
- 安全: 所有动作 try/except 捕获, dry_run 支持; 不抛异常, 不中断业务

存储: DATA_DIR/heal_history.json (原子写, 上限 200 条, 读路径在调用时解析以配合测试隔离)。
"""
import json
import logging
import os
import threading
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)

_WRITE_LOCK = threading.RLock()  # RLock: persist 整段(读-改-写)持有, _save_history 内重入
_HEAL_HISTORY_MAX = 200


@dataclass
class HealAction:
    """自愈动作: run() 必须幂等 (重复执行无害)"""
    name: str
    summary: str
    asset_id: str  # None = 全局动作
    run: callable  # () -> (ok: bool, detail: str)
    idempotent: bool = True


# ─── 内建自愈动作 (全部幂等) ───

def _reload_parser():
    from data_parser import parser
    parser.reload()
    return True, "解析器已重载"


def _rebuild_views():
    from views_aggregator import views_aggregator
    views_aggregator.reload()
    return True, "视图聚合器已重建"


def _rerun_migrations():
    import db
    db.migrate()          # 幂等建表/补列 (历史兼容入口)
    db.apply_migrations()  # V5.3.0 (T-5.3.0.5): 版本化迁移 (补列已收归 0005)
    ok = db.schema_ok()
    return ok, "数据库迁移已重跑" if ok else "迁移重跑后 schema 仍异常"


HEAL_REGISTRY: dict = {
    "reload_parser": HealAction("reload_parser", "重载数据解析器 (从 CSV/DB 重读)", None, _reload_parser),
    "rebuild_views": HealAction("rebuild_views", "重建视图聚合器 (含前向填充后重载)", "calendar_views", _rebuild_views),
    "rerun_migrations": HealAction("rerun_migrations", "重跑数据库迁移 (幂等补表补列)", None, _rerun_migrations),
}

# 资产 → 该资产过期时应执行的自愈动作 (只对 stale_policy='heal' 的资产生效)
ASSET_HEAL_PLAN: dict = {
    "strategy_holdings": ["reload_parser", "rebuild_views"],
    "calendar_views": ["rebuild_views"],
}

# FR-750-O02: 资产 → 责任管道标签 (只读标注, 不改数据管道本身)
ASSET_PIPELINE_OWNER: dict = {
    "strategy_holdings": "策略持仓补数管道",
    "calendar_views": "日历视图聚合管道",
    "market_daily": "行情日线接入管道",
    "market_review": "AI 复盘生成管道",
    "daily_report": "日报生成管道",
    "weekly_report": "周报生成管道",
    "evaluation_history": "评估历史写入管道",
    "backup": "每日备份管道",
    "stock_info": "股票信息同步管道",
    "timing": "择时信号计算管道",
}


# ─── 僵尸态连续轮次 (只读标注, 供升级判定) ───

def _zombie_file() -> str:
    import paths
    return os.path.join(paths.DATA_DIR, "zombie_streak.json")


def _load_streaks() -> dict:
    p = _zombie_file()
    if not os.path.exists(p):
        return {}
    try:
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception as e:
        logger.warning("zombie_streak.json 读取失败, 按空处理: %s", e)
        return {}


def _save_streaks(state: dict) -> None:
    p = _zombie_file()
    tmp = p + ".tmp"
    with _WRITE_LOCK:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        os.replace(tmp, p)


# ─── 持久化 (时间线) ───

def _heal_file() -> str:
    import paths
    return os.path.join(paths.DATA_DIR, "heal_history.json")


def _load_history() -> list:
    p = _heal_file()
    if not os.path.exists(p):
        return []
    try:
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception as e:  # pragma: no cover - 防御损坏文件
        logger.warning("heal_history.json 读取失败, 按空处理: %s", e)
        return []


def _save_history(store: list) -> None:
    p = _heal_file()
    tmp = p + ".tmp"
    with _WRITE_LOCK:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(store, f, ensure_ascii=False, indent=2)
        os.replace(tmp, p)


def persist(records: list, max_len: int = None) -> None:
    """追加自愈记录到时间线 (超出上限截断尾部)"""
    cap = max_len or _HEAL_HISTORY_MAX
    with _WRITE_LOCK:  # T-5.0.4: 读-改-写整段加锁, 防并发丢记录
        store = _load_history()
        store.extend(records)
        _save_history(store[-cap:])


def heal_history(limit: int = 100) -> list:
    return _load_history()[-limit:]


def stale_zombie_report(cycle: dict = None, limit: int = 50) -> list:
    """FR-750-O02 只读查询: still 资产 / 最近数据日期 / 责任管道 / 期望补齐时间 / 失败原因 / 连续轮次。

    传入 cycle 时为纯函数 (便于测试与离线分析); 不传则基于最近一轮巡检摘要。
    只读, 不触发自愈、不修改任何数据。
    """
    cycle = cycle or {}
    streaks = cycle.get("unresolved_streak") or {}
    rows = []
    for d in (cycle.get("still_details") or []):
        aid = d.get("asset_id")
        row = dict(d)
        row.setdefault("pipeline", ASSET_PIPELINE_OWNER.get(aid, "未标注责任管道"))
        row.setdefault("unresolved_streak", int(streaks.get(aid) or 0))
        rows.append(row)
    return rows[:max(1, limit)]


# ─── FR-754-D01: stale/as_of/reason 统一契约（与 FR-750-O02 同源，单一来源） ───
# 只在此处定义三字段语义；API 端点只透传，不得另造一套。

TIMING_SIGNAL_EMPTY_CODE = "TIMING_SIGNAL_MISSING"


def stale_contract(asset_id: str, now: datetime = None, calendar=None,
                   cycle: dict = None) -> dict:
    """FR-754-D01: 返回 {stale: bool, as_of: str|null, reason: str|null}。

    单一事实源 = FR-750-O02 已建数据源:
    - 新鲜度状态取自 reliability.freshness.status_summary() 的同一份 items
      （即 heal.inspect() / run_cycle() 使用的判定，不另算日期差）;
    - as_of = 该 item 的 latest_date（age 资产回退 last_update），与 O02 still_details 同源;
    - reason 优先逐字复用 stale_zombie_report(cycle) 的 reason; 无 cycle 时按
      ASSET_PIPELINE_OWNER + 同一 item 字段组装，不引入第二套状态判定。
    status != 'fresh' 一律 stale=True（missing/unknown 同样不可当正常数据消费）。
    """
    from reliability import freshness

    summary = freshness.status_summary(now=now, calendar=calendar)
    item = next((i for i in (summary.get("items") or [])
                 if i.get("asset_id") == asset_id), None)
    if item is None:
        return {
            "stale": True,
            "as_of": None,
            "reason": f"资产 {asset_id} 未登记于新鲜度清单，无法确认数据新鲜度，需核对资产注册表",
        }
    status = item.get("status") or "unknown"
    stale = status != "fresh"
    as_of = item.get("latest_date") or item.get("last_update") or None
    reason = None
    if stale:
        o02_row = next((r for r in stale_zombie_report(cycle or {})
                        if r.get("asset_id") == asset_id), None)
        if o02_row and o02_row.get("reason"):
            reason = str(o02_row["reason"])
        else:
            pipeline = ASSET_PIPELINE_OWNER.get(asset_id, "未标注责任管道")
            bits = [str(item.get("name") or asset_id), f"状态={status}"]
            if item.get("latest_date"):
                bits.append(f"最近数据 {item['latest_date']}")
            if item.get("expected_latest"):
                bits.append(f"期望 {item['expected_latest']}")
            bits.append(f"责任管道={pipeline}")
            if status == "unknown":
                bits.append("新鲜度基准自身失效，无法判定，需核对交易日历")
            elif status == "missing":
                bits.append("尚无成功写入记录，需责任管道补数")
            else:
                bits.append("数据已过期，需责任管道补数")
            reason = "，".join(bits)
    return {"stale": bool(stale), "as_of": as_of, "reason": reason}


def timing_signal_contract(now: datetime = None, calendar=None,
                           cycle: dict = None) -> dict:
    """择时信号消费态: 复用同一契约，附机器可读空态标记（不是静默空数据）。"""
    contract = stale_contract("timing", now=now, calendar=calendar, cycle=cycle)
    contract["empty"] = bool(contract["stale"])
    contract["code"] = TIMING_SIGNAL_EMPTY_CODE if contract["empty"] else None
    return contract


def api_freshness_payload(now: datetime = None, calendar=None,
                          cycle: dict = None) -> dict:
    """FR-754-D01: API 透传载荷唯一组装处（views/focus 两高频端点共用）。

    失败时不抛异常打断业务查询，按"不可当正常数据消费"保守标注 stale。
    """
    try:
        return {
            "holdings": stale_contract("strategy_holdings", now=now, calendar=calendar, cycle=cycle),
            "timing_signal": timing_signal_contract(now=now, calendar=calendar, cycle=cycle),
        }
    except Exception as e:  # noqa: BLE001 — 新鲜度查询失败不得 500 业务端点
        logger.warning("FR-754-D01 新鲜度契约读取失败: %s", e)
        degraded = {"stale": True, "as_of": None,
                    "reason": f"数据新鲜度查询失败，不可作为最新数据消费: {e}"}
        return {
            "holdings": dict(degraded),
            "timing_signal": {**degraded, "empty": True, "code": TIMING_SIGNAL_EMPTY_CODE},
        }


# ─── 巡检 ───

def inspect(now: datetime = None, calendar=None) -> list:
    """健康巡检 → findings 列表 (不抛异常)

    每项: {kind, severity(info/warning/error), ...}
    kind ∈ stale_asset | db_schema | no_data | inspection_error
    """
    from reliability import freshness
    now = now or datetime.now()
    findings = []
    # 1) 数据资产新鲜度
    try:
        s = freshness.status_summary(now=now, calendar=calendar)
        for item in s["items"]:
            if item["status"] != "fresh":
                findings.append({
                    "kind": "stale_asset",
                    "severity": "warning" if item["status"] == "stale" else "info",
                    "asset_id": item["asset_id"],
                    "name": item["name"],
                    "status": item["status"],
                    "stale_policy": item["stale_policy"],
                    "expected_latest": item["expected_latest"],
                    "latest_date": item["latest_date"],
                    "last_update": item["last_update"],
                })
    except Exception as e:
        findings.append({"kind": "inspection_error", "severity": "error", "detail": f"新鲜度巡检异常: {e}"})
    # 2) 数据库 schema
    try:
        import db
        if not db.schema_ok():
            findings.append({"kind": "db_schema", "severity": "error", "detail": "数据库 schema 异常"})
    except Exception as e:
        findings.append({"kind": "db_schema", "severity": "error", "detail": f"db 检查异常: {e}"})
    # 3) 解析器可用数据
    try:
        from data_parser import parser
        if not parser.get_available_dates():
            findings.append({"kind": "no_data", "severity": "error", "detail": "解析器无可用交易日"})
    except Exception as e:
        findings.append({"kind": "no_data", "severity": "error", "detail": f"解析器异常: {e}"})
    return findings


# ─── 自愈 ───

def heal(findings: list, dry_run: bool = False, now: datetime = None) -> list:
    """按 findings 应用自愈动作 (幂等: 每轮每个动作只执行一次)

    只处理 stale_asset 且 stale_policy=='heal' 的资产, 按其 ASSET_HEAL_PLAN 执行。
    返回记录列表, 每项含 ok/detail; 动作异常被捕获, 不中断。
    """
    now = now or datetime.now()
    records = []
    applied = set()
    for f in findings:
        if f.get("kind") != "stale_asset" or f.get("stale_policy") != "heal":
            continue
        plan = ASSET_HEAL_PLAN.get(f.get("asset_id"), [])
        for action_name in plan:
            if action_name in applied:  # 幂等: 每轮只执行一次
                continue
            applied.add(action_name)
            action = HEAL_REGISTRY.get(action_name)
            rec = {
                "ts": now.isoformat(timespec="seconds"),
                "action": action_name,
                "summary": action.summary if action else f"未知动作 {action_name}",
                "asset_id": f.get("asset_id"),
                "target": f.get("status"),
                "dry_run": dry_run,
                "ok": None,
                "detail": "",
                "resolved": None,
            }
            if action is None:
                rec["ok"] = False
                rec["detail"] = f"未注册的自愈动作: {action_name}"
            elif dry_run:
                rec["ok"] = True
                rec["detail"] = "dry-run 未执行"
            else:
                try:
                    ok, detail = action.run()
                    rec["ok"] = bool(ok)
                    rec["detail"] = detail
                except Exception as e:
                    rec["ok"] = False
                    rec["detail"] = f"执行异常: {e}"
            records.append(rec)
    return records


# ─── 巡检 + 自愈循环 ───

def run_cycle(now: datetime = None, calendar=None, dry_run: bool = False,
              cycle_id: str = None) -> dict:
    """执行一轮 巡检→自愈→复检→记录时间线。

    返回摘要: {cycle_id, ts, dry_run, findings, findings_count, heal_attempted, heal_ok,
              heal_failed, resolved, still_affected, still_details, unresolved_streak, healthy}
    - healthy: 无 error 级 finding 且没有仍未解决的受影响资产
    - FR-755-O01: 每轮生成 cycle_id (可注入), 贯穿 heal/alert/delivery 日志可 grep 关联
    """
    from reliability import freshness
    now = now or datetime.now()
    if not cycle_id:
        from reliability import alerts as _alerts
        cycle_id = _alerts.new_cycle_id()
    findings = inspect(now=now, calendar=calendar)
    # v6.4 (FR-6.4.5): unknown = 基准本身失效，无法判断该资产是否过期，
    # 此时触发"自愈"只会做无意义的数据拉取，故排除。
    healable = [f for f in findings
                if f.get("stale_policy") == "heal" and f.get("status") != "unknown"]
    records = heal(findings, dry_run=dry_run, now=now)

    still = []
    still_details = []
    streaks = _load_streaks()
    if not dry_run:
        try:
            post = freshness.status_summary(now=now, calendar=calendar)
            post_items = post["items"]
            by_id = {i["asset_id"]: i["status"] for i in post_items}
            still = [f["asset_id"] for f in healable if by_id.get(f["asset_id"]) != "fresh"]
            for rec in records:
                rec["resolved"] = bool(rec.get("ok")) and rec.get("asset_id") not in still
            # FR-750-O02: 每个 still 资产标注失败原因/责任管道/期望补齐时间 + 连续轮次
            item_by_id = {i["asset_id"]: i for i in post_items}
            for f in healable:
                aid = f.get("asset_id")
                if aid not in still:
                    streaks[aid] = 0
                    continue
                item = item_by_id.get(aid) or {}
                acts = [r.get("action") for r in records if r.get("asset_id") == aid]
                ok_acts = [r.get("action") for r in records
                           if r.get("asset_id") == aid and r.get("ok")]
                streaks[aid] = int(streaks.get(aid) or 0) + 1
                still_details.append({
                    "asset_id": aid,
                    "name": f.get("name") or item.get("name") or aid,
                    "latest_date": item.get("latest_date") or f.get("latest_date"),
                    "expected_latest": item.get("expected_latest") or f.get("expected_latest"),
                    "pipeline": ASSET_PIPELINE_OWNER.get(aid, "未标注责任管道"),
                    "reason": (
                        f"自愈动作 {', '.join(a for a in acts if a) or '无'} 已执行 "
                        f"(成功 {len(ok_acts)}/{len(acts)}), 复检状态="
                        f"{item.get('status') or '未知'}, 需责任管道补数"),
                    "unresolved_streak": streaks[aid],
                })
            _save_streaks(streaks)
        except Exception:
            for rec in records:
                rec["resolved"] = None

    if records:
        try:
            persist(records)
        except Exception as e:  # pragma: no cover - 时间线写失败不致命
            logger.warning("自愈时间线写入失败: %s", e)

    errors = [f for f in findings if f.get("severity") == "error"]
    healthy = len(errors) == 0 and not still
    logger.info("[heal] cycle_id=%s findings=%d heal_ok=%d/%d resolved=%d still=%d healthy=%s",
                cycle_id, len(findings), sum(1 for r in records if r.get("ok")),
                len(records), sum(1 for r in records if r.get("resolved")),
                len(still), healthy)
    return {
        "cycle_id": cycle_id,
        "ts": now.isoformat(timespec="seconds"),
        "dry_run": dry_run,
        "findings": findings,
        "findings_count": len(findings),
        "heal_attempted": len(records),
        "heal_ok": sum(1 for r in records if r.get("ok")),
        "heal_failed": sum(1 for r in records if r.get("ok") is False),
        "resolved": sum(1 for r in records if r.get("resolved")),
        "still_affected": still,
        "still_details": still_details,
        "unresolved_streak": streaks,
        "healthy": healthy,
    }
