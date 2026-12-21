# 验收 v7.57.0 · 安全与收官

- **状态**：执行记录（工序 6-7 实况；2026-12-21 版本状态更新）。基线 7.49.0；本版为规划标号 v7.57.0 的开发成果，**本地已 bump 至 7.57.0；未打 tag / 未触发 CI / 未发镜像 / 未部署 / 未改密 / 未补数**。
- **日期**：2026-12-19
- **FR 范围**：FR-757-S01（P2，安全评估，只读）/ FR-757-Q01（P0，流程文档与验收状态回写收官）—— 2 条

## 1 交付清单

| FR | 实现 / 产出 | 测试 / 证据 |
|---|---|---|
| S01 第二弱口令与日志安全评估 | `docs/SECURITY-ASSESSMENT-v7.57.md`（16KB：资产/暴露面、双闸链、15 文件 22.7 MiB 日志全量扫描口径与命中逐行判定、残余风险 R1–R8、未实施建议）；`docs/DEV-HANDOVER.md` §11.7 单一来源登记（最小追加，未改他人段） | `tests/test_security_757.py`（20 例） + `.workbuddy/eval/run-757-security.log` |
| S01-R3 补登记（主理人执行） | `tests/test_no_unauthed_sensitive.py` 追加 `("post", "/api/system/reveal-secret", {"password": "x", "target": "tushare"})` 到 `SENSITIVE_ENDPOINTS` deny-by-default 清单（原清单漏登记该最敏感端点） | 该文件 + `test_security_757.py` + `test_secret_masking.py` 合跑 **109 passed** |
| Q01 流程文档与状态回写 | `docs/PRD-7.50-7.57-存量打磨与体验深化.md` 新增 §12（33 条 FR 状态总表 + 13 条"被实测推翻的评估假设"修订记录 + 七道流程清单回写检查）；`docs/DEV&TEST-PLAN` §14 补 7.56/7.57 行；本文件 | 见 §5 |

**授权边界（全部遵守）**：未改任何密码、未改 `.env`、未改业务代码（7.57 零业务代码改动）、未 bump 版本、未发版/打 tag/部署/重启/补数、未连远端。

## 2 判据逐条落定

| FR | 判据 | 结果 |
|---|---|---|
| S01 ① | 只读证明 `.env` 无覆盖时该功能是否可由 guest 触达（未授权 401/403） | **达成**。走真实依赖链（TestClient，不绕鉴权、不直调 handler，只 mock 环境变量/settings）：匿名→401「未登录或登录已过期」；坏/伪造 Bearer→401；guest + `admin123`→**403「需要管理员权限」**；guest 即使显式配了强查看口令→403（鉴权闸先于口令闸）；JWT 声明 `role=admin` 但 `sub=guest`→403（角色以服务端用户库为准，令牌不可提权）；admin 未显式配置时用 `admin123`→200 但 `success:false`「查看密码错误」（V4.1 兜底生效）；反相对照：显式配强口令时 admin→`success:true` 且 guest 仍 403。**结论：当前无法由 guest 触达，`admin123` 不可被利用。** |
| S01 ② | 全量日志 grep 不到 `webhook_url`/口令明文 | **有条件达成（如实披露）**。15 文件 22.7 MiB 全量扫描：`webhook_url`/`admin123`/`KEY_VIEW_PASSWORD`、飞书 hook 形态、`https?://…(feishu\|hook\|bot)…`、JWT `eyJ…`、`sk-…`、`Bearer <token>`、`password[:=]`/`pwd`/`passphrase`、`.env` 4 个凭据值（长度 44–64，只比键名不回显值）——**全部 0 命中**。**唯一命中**：默认口令字面 `admin/admin`×36、`guest/guest`×36（72/72 逐行核对全部匹配启动自检告警模板 `user_manager.py:212-225 default_password_warning()`，0 条越界），属既有设计、7.50 ops S01 已知接受，按授权未动；已加白名单守卫 `test_default_credential_mentions_are_only_startup_banner`（非横幅行打印口令即红）。 |
| S01 端点日志纪律 | 失败只记 target、成功不落密钥 | **达成**：`system.py:254` 失败仅 `logger.warning("密钥查看密码校验失败: target=%s", target)`；caplog 双向断言（探针口令不出现在日志；探针 `FUYAO_API_KEY` 完整值在响应里、日志里没有）。 |
| S01 授权项 | 改密码/配强口令不擅自动 | **未做（待大师授权）**：报告 §5 给出执行路径（写 ≥12 位随机强口令到 `.env` + 重启，属发版类动作）。 |
| Q01 ① | 每条 FR 状态落定（达成/未达成/降级+理由+授权人） | **达成**：PRD §12.1 表 33/33 条逐条落定，9 条带降级/待授权/待实测标注（写明理由与授权边界），0 条未达成、0 条虚报。 |
| Q01 ② | 缺一视为版本未完成 | **达成**：七道工序产物齐全并回写（PRD §12.3 检查表：调研/评估/PRD/开发计划/测试计划/测试执行/文档回写），8 份验收文档 v7.50–v7.57 逐一到位。 |

## 3 残余风险（报告 R1–R8，均为建议未实施）

| # | 风险 | 级别 | 本轮处置 |
|---|---|---|---|
| R1 | 弱口令哨兵 `"admin123"` 在 `config.py:62` 与 `secret_utils.py:48` 两处字面量重复，只改一处会使 V4.1 兜底失效 | 低（潜在中） | 未改（改业务代码超本 FR 只读授权）；建议收敛为单一来源常量 |
| R2 | `.env` 未配 `KEY_VIEW_PASSWORD` → 合法 admin 也看不了完整密钥（默认拒绝的副作用） | 非漏洞 | 需大师授权配强口令 |
| R3 | `reveal-secret` 漏登记 deny-by-default 清单 | 中 | **已闭环**：主理人补登记，109 passed |
| R4 | 审计行 `target=%s` 用户可控（仅 admin、失败路径） | 低 | 建议 target 白名单/截断 |
| R5 | 失败文案差异可作口令正确性 oracle（需 admin 令牌 + 600/min 限流） | 低 | 建议统一文案，优先级低 |
| R6 | 默认弱口令明文在仓库源码 | 低（兜底拒绝） | 保持兜底；删兜底须同步改断言 |
| R7 | 日志含默认口令字面（36+36，启动横幅） | 低（既有接受） | 要"零字面"须改告警文案（需授权） |
| R8 | 主弱口令 `guest/guest` 仍为默认 | 已知接受 | 未动 |

## 4 先红后绿说明（如实）

- 本版 S01 为**只读评估型 FR**：用例是对**现状**的刻画与守卫（写即绿），**不存在 RED→GREEN**，不伪造先红。
- 防"假绿"手段：`test_scanner_is_not_vacuous` 在临时目录植入 `admin123` 必命中（证明扫描器不是空转）；`test_scanner_is_not_vacuous` + 白名单守卫 + 双向 caplog 断言共同构成非空转证明。
- Q01 为文档回写型 FR，无可执行测试，证据为文档 diff 与本节表格。

## 5 主理人独立出口验证（2026-12-19）

```
# 7.57 本版（主理人独立复跑）
$ pytest tests/test_security_757.py -q
20 passed in 14.45s

$ pytest tests/test_no_unauthed_sensitive.py tests/test_security_757.py tests/test_secret_masking.py -q
109 passed in 24.22s

# 终局全量回归：7.50–7.57 全部 28 个测试文件（24 回归 + security_757 + no_unauthed_sensitive + secret_masking + ai_fallback_633）
$ pytest <28 files> -q
289 passed, 25 warnings in 122.82s (0:02:02)

# 门禁
bump_version.py --check → 5 类来源一致（APP_VERSION=7.49.0，未 bump）
check-templates.js → checked=9 failed=0
首屏预算门禁（test_bundle_budget_v534.py 随回归跑）→ 通过，1,399,973 B / 107 文件（<1,400,000）
```

## 6 出口结论

2 条 FR 达成（S01 判据① 达成、判据② 有条件达成；Q01 两条判据达成），主理人独立复验 **20 passed（本版）+ 109 passed（安全三件套）+ 289 passed（终局 28 文件全量回归）+ 门禁全过**，**7.57 出口通过，v7.50–v7.57 八版全部完成**。2026-12-21 已本地 bump 至 7.57.0；未发版/未打 tag/未改密/未部署/未重启/未补数。
