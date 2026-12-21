# 验收 v7.51.0 · 性能与等待体验

- **状态**：执行记录（工序 6-7 实况）。基线 7.49.0；本版为规划标号 v7.51.0 的开发成果，**未 bump/发版/打 tag**。
- **日期**：2026-12-18
- **FR 范围**：FR-751-E01 / E02 / E03 / I01（后端，含 2 条 P0）+ FR-751-U01（前端等待体验，P0）

## 1 交付清单

| FR | 实现 | 测试 | 证据 |
|---|---|---|---|
| E01 overview 单飞 | `backend/cache.py`（cached_singleflight）、`backend/api/v1/market.py`（overview 缓存+cache_hit） | `tests/test_perf_751_e01_overview.py`（5 例） | `run-751-backend.log` |
| E02 preview 负缓存 | `backend/api/v1/portfolio.py`（报价快照/负缓存/key 含 user） | `tests/test_perf_751_e02_preview.py`（5 例） | 同上 |
| E03 [req] 阶段归因 | `backend/main_new.py`（[req] 加 phase/cache_hit） | `tests/test_perf_751_e03_phase_log.py`（7 例） | 同上 |
| I01 降级链预算 | `backend/realtime_quotes.py`（三级预算+限流记忆+可注入时钟） | `tests/test_perf_751_i01_degrade_budget.py`（5 例） | 同上 |
| U01 等待三档反馈 | `frontend/js/wait-feedback-core.js`、`frontend/js/components/wait-feedback.js`、`frontend/js/wait-feedback-ui.js`、`frontend/dist/`（已重建） | `tests/test_wait_feedback_751.py`（9 例）、`tests/wait_feedback_probe.js` | `run-751-ui.log`、`reports/ux-wait/` 4 张快照 |

## 2 先红后绿 + 负向"改坏即红"

| FR | 红 | 绿 | 负向注入 |
|---|---|---|---|
| E01–I01（后端） | 10 failed/10 passed（`run-751-BEFORE-red.log`） | 22 passed | 4 条：`QC_751_NO_SINGLEFLIGHT=1`→计数5≠1；`QC_751_PREVIEW_KEY_NO_USER=1`→跨user串缓存；`QC_751_DISABLE_BUDGET=1`→1800ms>1500ms；注入无 phase 行→缺字段判红 |
| U01（前端） | 2 failed+7 errors（初始） | 9 passed | 集成缺陷：探针 `require('vue')` 相对路径在合跑时解析失败（7 errors），已改为绝对路径解析 `frontend/node_modules/vue` |

## 3 主理人独立出口验证（2026-12-18，不接受实现方自证）

```
# 7.51 全量新增测试合跑（关键：单测自证绿不代表集成绿）
$ PYTHONPATH= ./.venv/Scripts/python.exe -m pytest \
    tests/test_perf_751_e01_overview.py tests/test_perf_751_e02_preview.py \
    tests/test_perf_751_e03_phase_log.py tests/test_perf_751_i01_degrade_budget.py \
    tests/test_wait_feedback_751.py -q
31 passed in 15.13s

# 核心回归（缓存/AI口径/禁词/T1_FORBIDDEN/数据分层）
$ pytest tests/test_cache.py test_cache2.py test_ai_fallback_633.py \
    test_pattern_no_lookahead.py test_data_tier_guard.py -q
52 passed

# 模板编译
$ node frontend/scripts/check-templates.js
checked=9 failed=0
```

**关键发现（实现方自证未抓到）**：前端探针单独跑绿、与后端合跑 7 ERROR——根因是 Node 从 `tests/` 目录用相对路径找不到 `frontend/node_modules/vue`。已派成员用绝对路径修复，主理人复验单独 9 passed、合跑 31 passed 均无 ERROR。这是"不接受实现方自证"门禁的实际价值。

## 4 判据逐条落定

| FR | 判据 | 结果 |
|---|---|---|
| E01 | 并发5单次/warm≤800ms/cache_hit/负向必红 | 达成（TTL=10s 建议值待 POC） |
| E02 | 同user单次/跨user隔离/degraded负缓存/T1_FORBIDDEN | 达成（key=preview_quotes:u=<user>:codes=<sorted>；TTL=3s 建议值） |
| E03 | phase/cache_hit/9s可定位/脱敏/无phase必红 | 达成（未改 correction 端点逻辑，符合边界） |
| I01 | 三级≤1500ms/budget_exceeded/限流5min/200+degraded | 达成（守护线程超时不强制杀死，已知残留风险） |
| U01 | 三档 DOM/aria-busy/取消无pending/截图/高度≤150px | 达成（截图见 reports/ux-wait/；判据只测等待反馈不测响应时长，与后端不重叠） |

## 5 连带发现 / 遗留（如实记录）

1. **correction 9s 根因仍未证实**：本轮交付 phase 取证设施，未改 correction 端点（按铁律，根因未证实前不改）；日志 phase=compute 表示"非上游/非排队"，真实根因待部署后取证。
2. **warm P95≤800ms / ≤1500ms 预算为注入时钟/spy 边界下实测**，非线上真实日志达标值；线上效果待部署后 `[req]` 日志取证。
3. **akshare/tushare 无原生 timeout**：用守护线程 `_run_bounded` 做硬上限，超时后线程不强制杀死（daemon 随进程退出），属已知残留风险，不影响请求返回（200+degraded）。
4. **本地全量基线仍挂起**：沿用 7.50 记录（本地某测试卡住，CI 8min），本版以成员自验证 + 主理人 31/52 出口验证为依据，不谎称全量基线全绿。
5. **dist 构建一次 ENOTEMPTY**：主理人手动重复触发构建时与成员操作冲突报 npm ENOTEMPTY；成员已于 20:32 成功重建（index-DgpthKSu.js + lazy-entry-HRxrTuCi.js），index.html 引用新 hash，产物一致，无遗留问题。

## 6 出口结论

5 条 FR 全部达成，负向"改坏即红"实证通过，主理人独立复验 31 passed + 52 回归 + 模板编译 failed=0 + dist 同步，**7.51 出口通过，可进入 7.52**。未做任何破坏性操作（未改密/未 bump/未发版/未打 tag/未部署/未重启/未补数）。
