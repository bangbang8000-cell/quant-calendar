# 安全评估报告 — v7.57 · FR-757-S01（第二弱口令与日志安全评估）

| 项 | 内容 |
|---|---|
| 版本 / FR | v7.57.0 / **FR-757-S01**（P2，承 ops S01「第一弱口令」同口径） |
| 判据来源 | `docs/PRD-7.50-7.57-存量打磨与体验深化.md` §5.8；`docs/DEV&TEST-PLAN-7.50-7.57-存量打磨与体验深化.md` §8.2（TC-757-S-01 / TC-757-S-02） |
| 评估人 | security-engineer（安思危） |
| 评估日期 | 2026-12-19 |
| 评估方式 | **只读评估**：代码/配置只读巡检 + 日志全量扫描 + 真实依赖链 HTTP 用例（TestClient） |
| 授权边界 | 未改密码、未改 `.env`、未改业务代码、未 bump 版本、未发版/打 tag/部署/重启/补数（全部遵守） |
| 交付物 | `tests/test_security_757.py`（20 条）、本报告 |

---

## 0. 结论速览

| # | 问题 | 结论 | 判定 |
|---|---|---|---|
| 1 | `.env` 无覆盖时，「查看完整密钥」是否可由 **guest** 触达？ | **不可触达**：匿名 401 / guest 403 / 角色伪造 403；带正确弱口令 `admin123` 亦不放行 | 判据① **达成** |
| 2 | 默认弱口令 `KEY_VIEW_PASSWORD=admin123` 是否可被利用？ | **不可利用**：双闸（① `Depends(get_admin_user)` ② V4.1 兜底「默认口令视为未配置→拒绝」） | 判据① **达成** |
| 3 | 全量日志（含轮转）能否 grep 到 `webhook_url` / 口令明文？ | `webhook_url`、`admin123`、`KEY_VIEW_PASSWORD`、飞书 hook URL、JWT/sk- 形态：**0 命中**；`.env` 4 个凭据值：**0 命中**。<br>**唯一命中**：默认口令字面 `admin/admin`×36 + `guest/guest`×36，全部来自**启动自检告警横幅**（既有设计，7.50 S01 已知接受，未改动） | 判据② **有条件达成**（见 §3.3 判定口径） |
| 4 | `reveal-secret` 端点日志是否只记 `target` 不记口令/密钥？ | **是**：失败只记 `target=%s`，成功路径零日志；已用 caplog 双向断言 | 达成（证据 §3.4） |

**放行建议：本 FR 评估通过（不改密码 = 当前最安全姿态）。** 后续若要「能看完整密钥」，需大师授权显式配置强口令，见 §5。

---

## 1. 资产与暴露面（第 1 步：摸资产）

| 资产 | 位置 | 说明 |
|---|---|---|
| 查看密钥端点 | `backend/api/v1/system.py:243-282` `POST /api/system/reveal-secret` | 返回 `sxsc_tushare` / `tushare` / `fuyao` / `ai:<vendor>` 的**完整** token/key |
| 查看口令配置 | `backend/config.py:61-62` `KEY_VIEW_PASSWORD: str = "admin123"` | 默认弱口令（代码默认值，可直接被 `.env` 覆盖） |
| 口令校验 | `backend/secret_utils.py:42-50` `verify_key_view_password()` | `hmac.compare_digest` 常量时间比较；空口令拒绝；**V4.1 兜底**：`os.environ["KEY_VIEW_PASSWORD"] is None and settings.KEY_VIEW_PASSWORD == "admin123"` → 直接 `return False` |
| 端点鉴权 | `backend/api/v1/system.py:244` `_: Dict = Depends(get_admin_user)`；`backend/auth.py:105` `get_current_active_user` → `backend/auth.py:124-134` `get_admin_user` | 非 admin → 403「需要管理员权限」；未登录/坏令牌 → 401「未登录或登录已过期」 |
| 失败审计日志 | `backend/api/v1/system.py:254` `logger.warning("密钥查看密码校验失败: target=%s", target)` | 只记 `target`，不记 `password`、不记 `secret` |
| 运行时日志 | `logs/`（15 个文件，22.7 MiB，含 `app.log*` / `app.json.log*` / `start-*.log`） | 判据② 扫描对象 |
| 当前显式覆盖状态 | 仓库根 `.env`：`grep -c KEY_VIEW_PASSWORD .env` = **0**；进程环境 `KEY_VIEW_PASSWORD` **unset** | 即 V4.1 兜底**生效中** |

---

## 2. 判据① 未授权不可触达 — 证据

### 2.1 只读取证方式
用 `fastapi.testclient.TestClient(main_new.app)` 走**真实依赖链**（`get_current_user → get_current_active_user → get_admin_user → handler`），
**不绕过鉴权、不直接调用 `reveal_secret()`**；令牌由真实签发通道 `auth.create_access_token()` 生成（含 `iss`/`aud`/`ver`/`jti` 校验），
只 mock 外部边界（环境变量 / `settings.KEY_VIEW_PASSWORD`）。

### 2.2 实测矩阵（`tests/test_security_757.py` 20 passed）

| 用例 | 身份 | 请求体 | 结果 | 断言 |
|---|---|---|---|---|
| `test_anonymous_rejected_401` | 匿名 | `{"password":"admin123","target":"tushare"}` | **401** `{"detail":"未登录或登录已过期"}` | 401 且响应无 `secret` |
| `test_garbage_bearer_rejected_401` | 坏令牌 | 同上 | **401** | 401 且无 `secret` |
| `test_guest_rejected_403` | guest | 同上 | **403** `{"detail":"需要管理员权限"}` | 403 且无 `secret` |
| `test_guest_rejected_even_when_view_password_configured` | guest | 显式强口令 | **403** | 鉴权闸先于口令闸，不因配置放宽 |
| `test_token_role_forge_does_not_escalate` | JWT 声明 `role=admin` 但 `sub=guest` | `admin123` | **403** | 角色以服务端用户库为准，令牌声明不可越权 |
| `test_anonymous_rejected_even_when_view_password_configured` | 匿名 | 显式强口令 | **401** | 配置强口令也不放匿名 |
| `test_admin_default_weak_password_denied_by_fallback` | admin | `admin123`（`.env`/环境未配置） | **200 + `{"success":false,"message":"查看密码错误"}`** | 无 `secret` 字段（V4.1 兜底生效） |
| `test_admin_wrong_password_denied` | admin | 错误口令 | 200 + `success:false` | 无 `secret` |
| `test_admin_empty_password_denied` | admin | `""`（显式配强口令） | 200 + `success:false` | 空口令一律拒绝 |
| `test_old_weak_default_no_longer_works_after_explicit_config` | admin | `admin123`（已配强口令） | 200 + `success:false` | 配强口令后旧弱口令立即失效 |
| `test_configured_strong_password_opens_gate_for_admin_only` | admin / guest | 正确强口令 | admin → 200 `success:true`；guest → **403** | **反向对照**：证明用例不是「永远为假」的空断言；两闸独立 |
| `test_code_default_is_the_documented_weak_sentinel` | — | — | `Settings.model_fields["KEY_VIEW_PASSWORD"].default == "admin123"` | 默认哨兵与 V4.1 兜底比对值同源（现为字面量两处，见 R1） |
| `test_env_file_has_no_weak_override` | — | — | `.env` 无 `KEY_VIEW_PASSWORD` 键（现状） | 若将来写入，必须有值且非弱口令、长度 ≥ 8 |

> 未授权判定：**匿名一律 401；非 admin（guest）一律 403；admin 且未显式配置查看口令一律 `success:false`。三条同时成立 → guest/匿名完全不可触达。**

### 2.3 运行实例只读探针（补充，不构成判据）
本机未发现 QuantCalendar 运行实例：`127.0.0.1:8000` 无监听（`curl` 返回 `000`）；`127.0.0.1:8001` 为其它应用（`/api/health` 返回 `robot-autotest`，`/api/system/reveal-secret` 404）。
故本次证据以「真实依赖链 TestClient 实测」为准（本机无实例可打，如实记录为偏差）。

---

## 3. 判据② 日志脱敏巡检 — 证据

### 3.1 扫描范围
`logs/` 全量 **15 个文件 / 23,818,148 B（22.7 MiB）**，含 `app.log`、`app.json.log` 及全部轮转 `*.log.2026-12-xx`、`start-20261214-dev-*.log`。

### 3.2 扫描结果（只报命中数与键名，不回显任何密钥值）

| 模式 | 命中文件数 | 命中行数 | 判定 |
|---|---|---|---|
| `admin123` | 0 | 0 | 干净 |
| `KEY_VIEW_PASSWORD` | 0 | 0 | 干净 |
| `webhook_url` | 0 | 0 | 干净 |
| 飞书 hook URL 形态 `open\.feishu\.cn/open-apis/bot/v2/hook` | 0 | 0 | 干净 |
| 任意 `https?://…(feishu|hook|bot)…` | 0 | 0 | 干净 |
| JWT 形态 `eyJ[A-Za-z0-9_-]{20,}` | 0 | 0 | 干净 |
| `sk-…`（AI 厂商 key 形态） | 0 | 0 | 干净 |
| `Bearer <token>` | 0 | 0 | 干净 |
| `password\s*[:=]` / `pwd[:=]` / `passphrase` | 0 | 0 | 干净 |
| `.env` 凭据类键的**值**（`SECRET_KEY` / `FERNET_KEY` / `TUSHARE_TOKEN` / `SXSC_TUSHARE_TOKEN`，共 4 个非空值，长度 44–64） | 0 | 0 | **无凭据泄漏** |
| `admin/admin` | 3 | **36** | ⚠️ 命中，但全部为启动自检告警横幅（见 §3.3） |
| `guest/guest` | 3 | **36** | ⚠️ 命中，同上 |

扫描命令（可复跑，只读）：

```bash
# 关键词（文件数/行数均为 0）
grep -rai "webhook_url"            logs/ | wc -l   # 0
grep -rai "admin123"               logs/ | wc -l   # 0
grep -rai "KEY_VIEW_PASSWORD"      logs/ | wc -l   # 0
grep -raoiE 'open\.feishu\.cn/open-apis/bot/v2/hook' logs/ | wc -l   # 0
grep -raEo 'eyJ[A-Za-z0-9_-]{20,}' logs/ | wc -l   # 0
grep -raEo 'sk-[A-Za-z0-9_-]{16,}' logs/ | wc -l   # 0
grep -raEo 'Bearer [A-Za-z0-9._-]{10,}' logs/ | wc -l   # 0
# 默认口令字面（唯一命中，来源=启动告警横幅）
grep -rao '.\{0,30\}guest/guest.\{0,40\}' logs/ | sed 's/^[^:]*://' | sort | uniq -c
grep -rao '.\{0,30\}admin/admin.\{0,40\}' logs/ | sed 's/^[^:]*://' | sort | uniq -c
```

### 3.3 唯一命中项判定（如实披露）

命中形态（全部 72 行逐行校验：**72/72 均匹配启动告警模板，0 条越界**）：

- `⚠️ 管理员密码仍为默认口令 (admin/admin)! 请立即登录后在系统配置中修改密码。` × 36
- `⚠️ 访客账户仍为默认口令 (guest/guest)! 建议修改或保持禁用。` × 36

来源：`backend/user_manager.py:212-225` `default_password_warning()`（v6.4 FR-6.4.6 起，由 `main_new`/`__main__` 启动时输出），
**属启动自检告警**（提醒运维轮换默认口令），非业务请求日志、非凭据落盘；对应「第一弱口令（admin/admin、guest/guest）」，
已于 7.50 ops S01 由大师裁定为**已知接受风险、不动**。

**判定口径（明确、可复核）**：
- 判据② 的「口令明文」指**真实生产凭据 / 查看口令 / 密钥值** → **0 命中，达成**；
- **默认口令字面**作为启动告警存在于日志 → **命中但为既有设计**，登记为已知接受（见 R7）；若后续要求「日志零口令字面」，需要改告警文案（改文案=改业务代码，超出本 FR「只读评估」授权，未做）。
- 已加**白名单型回归守卫** `test_default_credential_mentions_are_only_startup_banner`：只允许这两条横幅模板出现默认口令字面，**任何其它日志行打印口令即红**（改坏即红）。

### 3.4 `reveal-secret` 端点日志纪律（专项核对）

| 用例 | 断言 | 结果 |
|---|---|---|
| `test_failure_logs_target_without_password` | 用探针口令 `probe-view-pw-757-must-not-leak` 打 admin 失败路径 → 日志含 `target=tushare`、**不含**探针口令 | 通过 |
| `test_success_does_not_log_resolved_secret` | 显式配强口令 + `FUYAO_API_KEY=fuyao-probe-secret-757-must-not-leak` 走成功路径 → 响应含完整密钥，**日志不含密钥明文** | 通过 |
| `test_scanner_is_not_vacuous` | 向临时目录植入 `admin123` → 扫描器必须命中 | 通过（证明扫描非空转） |

---

## 4. 残余风险与建议

| 编号 | 风险 | 严重级 | 现状 | 建议（不改代码，交主理人/大师裁决） |
|---|---|---|---|---|
| **R1** | 默认弱口令哨兵 `"admin123"` 在两处字面量重复：`config.py:62` 与 `secret_utils.py:48`。若只改一处，V4.1 兜底失效 → 弱口令变可利用 | 低（潜在中） | 两处一致，兜底生效 | 收敛为单一来源常量（如 `config.DEFAULT_KEY_VIEW_PASSWORD`），并让 `test_code_default_is_the_documented_weak_sentinel` 同时守护；**本 FR 未改**（跨文件改动非只读评估范围） |
| **R2** | `.env` 未配置 `KEY_VIEW_PASSWORD` → 合法 admin **也无法**查看完整密钥（`success:false`） | 功能副作用（非漏洞） | 有意为之的「默认拒绝」 | 若业务需要查看完整密钥：由大师授权，在 `.env` 写入**强口令（≥12 位随机）** 并重启；此时 `test_old_weak_default_no_longer_works_after_explicit_config` / `test_configured_strong_password_opens_gate_for_admin_only` 仍绿 |
| **R3** | `POST /api/system/reveal-secret` **未登记**在 `tests/test_no_unauthed_sensitive.py` 的 deny-by-default 敏感端点清单（该清单无此路径）→ 若将来有人摘掉 `Depends(get_admin_user)`，全局清单不会报警 | 中 | 现有两道守卫：`test_secret_masking.py::TestRevealSecret` + 本次 `tests/test_security_757.py` | 建议（由对应归属方）把 `("post", "/api/system/reveal-secret", {"password":"admin123","target":"tushare"})` 追加进该清单；**本 FR 未改他人文件** |
| **R4** | 日志注入：`logger.warning("…target=%s", target)` 的 `target` 为用户可控字符串，含 `\n` 可伪造日志行（仅 admin 可触达，且失败路径才会触发） | 低 | 未处置 | 建议对 `target` 做白名单校验/截断（如 `target[:64].replace("\n"," ")`）；或校验 `target` 合法性先于口令 |
| **R5** | 失败响应与「未知目标类型」响应时延/文案差异（口令错 `查看密码错误` vs 口令对但目标不存在 `未知的目标类型`）→ 可做口令正确性的 oracle | 低 | 需 admin 令牌才可打，且失败有速率限制（全局 600/min） | 如要消除：对「口令错」与「目标未知」统一回同一文案；优先级低 |
| **R6** | 默认弱口令 `admin123` 明文写在仓库源码（`config.py:62`） | 低（已公开默认值，且兜底拒绝） | V4.1 兜底使其不可利用 | 保持兜底；若将来删除兜底必须同步改本文件断言（守卫已在） |
| **R7** | 日志中含默认口令字面 `admin/admin`×36 + `guest/guest`×36（启动自检告警） | 低（既有接受） | 7.50 S01 大师裁定不动 | 若要「日志零口令字面」：改 `user_manager.default_password_warning()` 文案为不含字面（如「管理员仍在使用默认口令」）；属改代码，需授权 |
| **R8** | 主弱口令 `guest/guest` 本身仍为默认（7.50 S01 已知接受风险） | 已知接受 | 未改动（严禁动） | 维持现状；建议生产部署时禁用或改密 guest（需大师授权） |

**未发现阻塞级（Blocking / 高危）问题。**

---

## 5. 若大师授权「改密 / 配强口令」— 建议执行路径（本次未做）

1. 在仓库根 `.env` 追加 `KEY_VIEW_PASSWORD=<≥12 位随机串>`（不入库/不入日志）；
2. 重启服务（需授权）；
3. 复跑本文件 20 条 + `tests/test_secret_masking.py` + `tests/test_fuyao_secret_guard.py` + `tests/test_auth.py`，全绿；
4. 复跑判据② 扫描命令，确认新口令未出现在日志；
5. 更新本报告 §0/§3 的「现状」栏与 `test_env_file_has_no_weak_override` 相关说明（该用例对强口令覆盖保持绿）。

> 授权前不建议动 `.env` / 密码 / 告警文案。

---

## 6. 自验证记录（实跑）

| 项 | 命令 | 结果 |
|---|---|---|
| 本 FR 用例 | `PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/test_security_757.py -q` | **20 passed**（18.3s） |
| 相关安全回归 | `… pytest tests/test_secret_masking.py tests/test_fuyao_secret_guard.py tests/test_auth.py -q` | **34 passed**（12.7s） |
| 版本门禁 | `… scripts/bump_version.py --check` | 通过：`APP_VERSION=7.49.0`，README/HANDOVER/pkg/tag 一致（**未 bump**） |
| 日志扫描 | §3.2 命令集 | 命中/未命中见 §3.2 |
| 归档 | `D:/MyCoding/QuantCalendar/.workbuddy/eval/run-757-security.log` | 已落盘 |

**偏差/限制（如实说明）**
1. 计划表 T-757-S1 拟定文件名 `tests/test_keyview_exposure_757.py`，按主理人指定实际落 `tests/test_security_757.py`（内容等价覆盖 TC-757-S-01/02）。
2. 本机无 QuantCalendar 运行实例（8000 无监听；8001 是别的应用），未做「线上实例探针」，判据① 以真实依赖链 TestClient 为准。
3. 判据② 存在默认口令字面命中（§3.3），判定为「有条件达成（既有接受）」而非「零命中」，已在 §4 R7 登记。
4. 未改任何密码 / `.env` / 业务代码；未 bump / 发版 / tag / 部署 / 重启 / 补数。
5. 跨文件改进项（R1 单一来源、R3 敏感清单登记、R4 日志注入、R7 告警文案）**仅建议未实施**，因超出「只读评估」授权且涉及他人归属文件。
