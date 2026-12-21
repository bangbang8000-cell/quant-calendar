# -*- coding: utf-8 -*-
"""FR-757-S01 (v7.57): 第二弱口令 KEY_VIEW_PASSWORD 暴露面 + 日志脱敏（只读评估）

判据（PRD §5.8 FR-757-S01 / DEV&TEST-PLAN §8.2 TC-757-S-01/02）:
  ① 只读证明 `.env` 无覆盖时「查看完整密钥」功能是否可由 guest 触达（未授权返回 401/403）
  ② 全量日志 grep 不到 webhook_url / 口令明文

本文件是**只读评估**：不改密码、不改 .env、不改业务代码；
只用 TestClient 走真实依赖链（get_current_user → get_current_active_user → get_admin_user），
不绕过鉴权直接调用 handler；只 mock 外部边界（环境变量 / settings）。

单一来源（登记 docs/DEV-HANDOVER.md §11.7）:
  - 默认弱口令哨兵: backend/config.py `Settings.KEY_VIEW_PASSWORD = "admin123"`
  - V4.1 兜底拒绝: backend/secret_utils.py `verify_key_view_password`
  - 端点鉴权: backend/api/v1/system.py `reveal_secret(... Depends(get_admin_user))`
  - 审计日志行: `密钥查看密码校验失败: target=%s`（只记 target，不记 password/secret）
"""
import logging
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[1]
LOGS_DIR = REPO_ROOT / "logs"
ENV_FILE = REPO_ROOT / ".env"

ENDPOINT = "/api/system/reveal-secret"
WEAK_DEFAULT_PW = "admin123"

# 判据② 的关键词（口令明文 / 查看密码键 / webhook_url）
FORBIDDEN_LOG_KEYWORDS = ("admin123", "KEY_VIEW_PASSWORD", "webhook_url")
# 飞书机器人 hook 形态（真实 webhook_url 的判别式）
FEISHU_HOOK_RE = re.compile(r"open\.feishu\.cn/open-apis/bot/v2/hook", re.I)
# .env 中「凭据类」键名（只用于取长度/查泄漏，绝不打印值）
_ENV_SECRET_KEY_RE = re.compile(r"(TOKEN|KEY|SECRET|PASSWORD|WEBHOOK)", re.I)


# ─── fixtures / helpers ──────────────────────────────────────────

@pytest.fixture(scope="module")
def client():
    """真实 FastAPI 应用 + 真实依赖链的测试客户端（不 mock 任何鉴权函数）"""
    from main_new import app
    return TestClient(app)


def _bearer(username: str, role: str) -> dict:
    """用真实签发通道(JWT)拿到令牌；令牌里的 role 只是声明，服务端以用户库为准"""
    from auth import create_access_token
    from user_manager import user_manager
    assert user_manager.get_user(username) is not None, f"测试前置失败: 用户 {username} 不存在"
    return {"Authorization": "Bearer " + create_access_token({"sub": username, "role": role})}


@pytest.fixture
def default_pw_state(monkeypatch):
    """还原「.env 未覆盖 KEY_VIEW_PASSWORD」现场：进程环境无该变量、settings 为默认弱口令"""
    monkeypatch.delenv("KEY_VIEW_PASSWORD", raising=False)
    from config import settings
    monkeypatch.setattr(settings, "KEY_VIEW_PASSWORD", WEAK_DEFAULT_PW)
    return settings


# ─── 判据① 未授权 / 越权不可触达（走真实依赖链） ─────────────────

class TestRevealSecretAuthChain:
    def test_anonymous_rejected_401(self, client, default_pw_state):
        """匿名（无 token）→ 401；请求体里带正确弱口令也进不去"""
        r = client.post(ENDPOINT, json={"password": WEAK_DEFAULT_PW, "target": "tushare"})
        assert r.status_code in (401, 403), f"匿名应被拒绝(401/403)，实际 {r.status_code}"
        assert r.status_code == 401
        assert "secret" not in r.text

    def test_garbage_bearer_rejected_401(self, client, default_pw_state):
        """伪造/损坏的 Bearer 令牌 → 401（与匿名同口径）"""
        r = client.post(ENDPOINT, json={"password": WEAK_DEFAULT_PW, "target": "tushare"},
                        headers={"Authorization": "Bearer not-a-real-jwt"})
        assert r.status_code == 401
        assert "secret" not in r.text

    def test_guest_rejected_403(self, client, default_pw_state):
        """guest 角色（非 admin）+ 弱口令 → 403 需要管理员权限"""
        r = client.post(ENDPOINT, json={"password": WEAK_DEFAULT_PW, "target": "tushare"},
                        headers=_bearer("guest", "guest"))
        assert r.status_code == 403, f"guest 应 403，实际 {r.status_code}: {r.text[:120]}"
        assert "管理员" in r.text
        assert "secret" not in r.text

    def test_guest_rejected_even_when_view_password_configured(self, client, monkeypatch):
        """显式配置了强查看口令，guest 依然 403（鉴权依赖先于口令校验，不因配置放宽）"""
        monkeypatch.setenv("KEY_VIEW_PASSWORD", "Strong-View-Pw-757")
        from config import settings
        monkeypatch.setattr(settings, "KEY_VIEW_PASSWORD", "Strong-View-Pw-757")
        r = client.post(ENDPOINT, json={"password": "Strong-View-Pw-757", "target": "tushare"},
                        headers=_bearer("guest", "guest"))
        assert r.status_code == 403
        assert "secret" not in r.text

    def test_token_role_forge_does_not_escalate(self, client, default_pw_state):
        """令牌里把 role 改成 admin（sub 仍是 guest）→ 仍 403：角色以服务端用户库为准"""
        r = client.post(ENDPOINT, json={"password": WEAK_DEFAULT_PW, "target": "tushare"},
                        headers=_bearer("guest", "admin"))
        assert r.status_code == 403, f"角色伪造应被服务端用户库挡住，实际 {r.status_code}"
        assert "secret" not in r.text

    def test_anonymous_rejected_even_when_view_password_configured(self, client, monkeypatch):
        """即使显式配了强查看口令，匿名仍 401"""
        monkeypatch.setenv("KEY_VIEW_PASSWORD", "Strong-View-Pw-757")
        from config import settings
        monkeypatch.setattr(settings, "KEY_VIEW_PASSWORD", "Strong-View-Pw-757")
        r = client.post(ENDPOINT, json={"password": "Strong-View-Pw-757", "target": "tushare"})
        assert r.status_code == 401
        assert "secret" not in r.text


class TestRevealSecretWeakDefaultPassword:
    def test_admin_default_weak_password_denied_by_fallback(self, client, default_pw_state):
        """admin + 默认弱口令 admin123，且 .env/环境未显式配置 → V4.1 兜底拒绝(success:false)"""
        r = client.post(ENDPOINT, json={"password": WEAK_DEFAULT_PW, "target": "tushare"},
                        headers=_bearer("admin", "admin"))
        assert r.status_code == 200
        body = r.json()
        assert body["success"] is False, f"默认弱口令不应放行: {body}"
        assert "secret" not in body
        assert "密码" in body.get("message", "")

    def test_admin_wrong_password_denied(self, client, default_pw_state):
        """admin + 错误口令 → success:false，且不回显 secret"""
        r = client.post(ENDPOINT, json={"password": "definitely-wrong-757", "target": "tushare"},
                        headers=_bearer("admin", "admin"))
        assert r.status_code == 200
        body = r.json()
        assert body["success"] is False
        assert "secret" not in body

    def test_admin_empty_password_denied(self, client, monkeypatch):
        """空口令一律拒绝（即使显式配了查看口令）"""
        monkeypatch.setenv("KEY_VIEW_PASSWORD", "Strong-View-Pw-757")
        from config import settings
        monkeypatch.setattr(settings, "KEY_VIEW_PASSWORD", "Strong-View-Pw-757")
        r = client.post(ENDPOINT, json={"password": "", "target": "tushare"},
                        headers=_bearer("admin", "admin"))
        assert r.status_code == 200
        assert r.json()["success"] is False
        assert "secret" not in r.json()

    def test_old_weak_default_no_longer_works_after_explicit_config(self, client, monkeypatch):
        """显式配置强查看口令后，旧的 admin123 立即失效"""
        monkeypatch.setenv("KEY_VIEW_PASSWORD", "Strong-View-Pw-757")
        from config import settings
        monkeypatch.setattr(settings, "KEY_VIEW_PASSWORD", "Strong-View-Pw-757")
        r = client.post(ENDPOINT, json={"password": WEAK_DEFAULT_PW, "target": "tushare"},
                        headers=_bearer("admin", "admin"))
        assert r.status_code == 200
        assert r.json()["success"] is False

    def test_configured_strong_password_opens_gate_for_admin_only(self, client, monkeypatch):
        """显式配置强口令后：admin 可通过口令闸；guest 仍 403（两闸独立）"""
        monkeypatch.setenv("KEY_VIEW_PASSWORD", "Strong-View-Pw-757")
        from config import settings
        monkeypatch.setattr(settings, "KEY_VIEW_PASSWORD", "Strong-View-Pw-757")
        r_admin = client.post(ENDPOINT, json={"password": "Strong-View-Pw-757", "target": "tushare"},
                              headers=_bearer("admin", "admin"))
        assert r_admin.status_code == 200
        assert r_admin.json().get("success") is True, "显式配置强口令时 admin 应可通过查看口令闸"
        r_guest = client.post(ENDPOINT, json={"password": "Strong-View-Pw-757", "target": "tushare"},
                              headers=_bearer("guest", "guest"))
        assert r_guest.status_code == 403


class TestKeyViewPasswordConfigSource:
    def test_code_default_is_the_documented_weak_sentinel(self):
        """默认弱口令哨兵单一来源：config.Settings 字段默认值 == "admin123"（供 V4.1 兜底识别）"""
        from config import Settings
        assert Settings.model_fields["KEY_VIEW_PASSWORD"].default == WEAK_DEFAULT_PW

    def test_env_file_has_no_weak_override(self):
        """只读巡检 .env：若写入了 KEY_VIEW_PASSWORD 覆盖，不得是弱口令且长度 >= 8

        现状（v7.57 评估快照）: .env 无该键 → 走 V4.1 兜底（默认 weak 口令被拒）。
        若将来大师授权轮换并按 .env 方式配置，本断言仍绿（只挡弱口令回退）。
        """
        if not ENV_FILE.exists():
            pytest.skip(".env 不存在（部署环境由外部注入）")
        lines = ENV_FILE.read_text(encoding="utf-8", errors="ignore").splitlines()
        kv = {}
        for line in lines:
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            kv[k.strip()] = v.strip().strip('"').strip("'")
        if "KEY_VIEW_PASSWORD" not in kv:
            return  # 现状：无覆盖 → V4.1 兜底生效
        val = kv["KEY_VIEW_PASSWORD"]
        assert val != WEAK_DEFAULT_PW, ".env 不得用默认弱口令覆盖 KEY_VIEW_PASSWORD"
        assert len(val) >= 8, "KEY_VIEW_PASSWORD 覆盖值强度不足（长度 < 8）"


# ─── 判据② 日志脱敏巡检 ─────────────────────────────────────────

def _scan_dir(root: Path, needles):
    """扫描目录下所有文件是否出现 needles=[(label, text)]；命中只带 label（不打印明文）"""
    hits = []
    scanned = 0
    total_bytes = 0
    for path in sorted(root.iterdir()):
        if not path.is_file():
            continue
        try:
            data = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        scanned += 1
        total_bytes += len(data)
        for label, text in needles:
            if text and text in data:
                hits.append((path.name, label))
    return hits, scanned, total_bytes


def _env_secret_values():
    """取 .env 中凭据类键的**非空值**用于泄漏比对（仅在本进程内用，不落盘/不打印）"""
    if not ENV_FILE.exists():
        return []
    out = []
    for line in ENV_FILE.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if _ENV_SECRET_KEY_RE.search(k) and len(v) >= 6:
            out.append((f".env:{k}", v))
    return out


@pytest.fixture(scope="module")
def logs_ready():
    if not LOGS_DIR.is_dir():
        pytest.skip("logs/ 目录不存在，跳过日志脱敏巡检")
    return LOGS_DIR


class TestLogRedaction:
    def test_scanner_is_not_vacuous(self, tmp_path):
        """扫描器自身「改坏即红」自检：放入含哨兵串的文件必须被扫出来"""
        planted = "admin123"
        (tmp_path / "planted.log").write_text(f"line1\npassword={planted}\n", encoding="utf-8")
        hits, scanned, _ = _scan_dir(tmp_path, [("planted", planted)])
        assert scanned == 1
        assert hits == [("planted.log", "planted")]

    def test_logs_contain_no_weak_password_or_webhook_key(self, logs_ready):
        """全量日志（含轮转）grep 不到 admin123 / KEY_VIEW_PASSWORD / webhook_url"""
        needles = [(kw, kw) for kw in FORBIDDEN_LOG_KEYWORDS]
        hits, scanned, total = _scan_dir(logs_ready, needles)
        assert scanned > 0 and total > 0, "日志巡检必须真读到内容（防空跑）"
        assert hits == [], f"日志命中敏感关键词: {hits}"

    def test_logs_contain_no_feishu_webhook_url(self, logs_ready):
        """全量日志（含轮转）无飞书机器人 webhook URL 形态"""
        hits = []
        scanned = 0
        total = 0
        for path in sorted(logs_ready.iterdir()):
            if not path.is_file():
                continue
            data = path.read_text(encoding="utf-8", errors="ignore")
            scanned += 1
            total += len(data)
            if FEISHU_HOOK_RE.search(data):
                hits.append(path.name)
        assert scanned > 0 and total > 0
        assert hits == [], f"日志命中飞书 webhook URL 形态: {hits}"

    def test_default_credential_mentions_are_only_startup_banner(self, logs_ready):
        """默认口令字面（admin/admin、guest/guest）只允许出现在启动自检告警横幅里

        评估事实（v7.57 快照）：两者各命中 36 处，全部来自
        `user_manager.default_password_warning()` 的启动告警（既有设计，7.50 S01 已知接受）；
        若任何其它日志行（业务/调试）打印了口令字面 → 本用例红。
        """
        templates = {
            "admin/admin": re.compile(r"管理员密码仍为默认口令 \(admin/admin\)"),
            "guest/guest": re.compile(r"访客账户仍为默认口令 \(guest/guest\)"),
        }
        hits = {k: 0 for k in templates}
        violations = []
        for path in sorted(logs_ready.iterdir()):
            if not path.is_file():
                continue
            for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                for literal, tmpl in templates.items():
                    if literal in line:
                        hits[literal] += 1
                        if not tmpl.search(line):
                            violations.append((path.name, lineno, literal))
        assert sum(hits.values()) > 0, "巡检未命中启动告警横幅（可能日志已清空）"
        assert violations == [], f"默认口令字面出现在启动横幅之外的日志行: {violations}"

    def test_logs_contain_no_env_secret_values(self, logs_ready):
        """全量日志不含 .env 中任一凭据值（比对只报键名，不回显值）

        CI 上 .env 不入库（或凭据键全为空）时没有可比对象，空跑只会制造假红，
        故按「无可比凭据」显式 skip 并说明原因；只要 .env 存在且解析出长度>=6 的
        凭据值，就维持原严格扫描（命中即红），不得因 skip 分支放宽判据。
        """
        needles = _env_secret_values()
        if not needles:
            reason = (".env 不存在，无凭据值可供比对（部署环境由外部注入）"
                      if not ENV_FILE.exists()
                      else ".env 存在但无长度>=6 的凭据类键值，无可比凭据")
            pytest.skip(reason)
        hits, scanned, total = _scan_dir(logs_ready, needles)
        assert scanned > 0 and total > 0
        assert [h[1] for h in hits] == [], f"日志疑似泄漏凭据（仅键名）: {hits}"


class TestRevealSecretLoggingDiscipline:
    def test_failure_logs_target_without_password(self, client, caplog, default_pw_state):
        """校验失败路径：日志只记 target，不记提交的口令"""
        probe_pw = "probe-view-pw-757-must-not-leak"
        with caplog.at_level(logging.INFO):
            r = client.post(ENDPOINT, json={"password": probe_pw, "target": "tushare"},
                            headers=_bearer("admin", "admin"))
        assert r.status_code == 200 and r.json()["success"] is False
        messages = "\n".join(rec.getMessage() for rec in caplog.records)
        assert "target=tushare" in messages, "失败审计行应记录 target"
        assert probe_pw not in messages, "日志泄漏了提交的查看口令"

    def test_success_does_not_log_resolved_secret(self, client, caplog, monkeypatch):
        """成功路径：响应返回完整密钥，但日志/审计行绝不落密钥明文"""
        probe_secret = "fuyao-probe-secret-757-must-not-leak"
        monkeypatch.setenv("KEY_VIEW_PASSWORD", "Strong-View-Pw-757")
        from config import settings
        monkeypatch.setattr(settings, "KEY_VIEW_PASSWORD", "Strong-View-Pw-757")
        monkeypatch.setenv("FUYAO_API_KEY", probe_secret)
        with caplog.at_level(logging.INFO):
            r = client.post(ENDPOINT, json={"password": "Strong-View-Pw-757", "target": "fuyao"},
                            headers=_bearer("admin", "admin"))
        assert r.status_code == 200
        body = r.json()
        assert body.get("success") is True and body.get("secret") == probe_secret
        messages = "\n".join(rec.getMessage() for rec in caplog.records)
        assert probe_secret not in messages, "日志泄漏了密钥明文"
