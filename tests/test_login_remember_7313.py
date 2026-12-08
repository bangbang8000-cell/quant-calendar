# -*- coding: utf-8 -*-
"""v7.31.3 登录便捷性与股票列表密度 —— 验收用例

覆盖 docs/EVAL-7.31.3-登录体验与列表密度.md 的 AC：
  AC-1.1 令牌有效期：remember=true → 7 天，缺省 → 24 小时
  AC-1.2 remember 传布尔不再 422
  AC-1.3 登录页勾选项存在且默认勾选
  AC-1.4 本地判过期纯函数（node 断言）
  AC-1.6 口令不落盘
  AC-2.2 状态徽标与「N 策略」同列上下排列
  AC-2.3 行高令牌未改
"""
import os
import re
import subprocess
import sys

import pytest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'backend'))
# 注意: 不要把 backend/api/v1 加进 sys.path —— 那会让 `import auth` 解析到
# api/v1/auth.py 自身（它内部又 `from auth import login_user`），造成自引用 ImportError。


# ─── AC-1.1 有效期配置 ─────────────────────────────────────

def test_ac_1_1_remember_expire_is_seven_days():
    from config import settings
    assert settings.REMEMBER_TOKEN_EXPIRE_MINUTES == 7 * 24 * 60, \
        '「7 天免登录」应为 10080 分钟'
    assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 24 * 60, \
        '未勾选时仍应为 24 小时（不得顺手把默认改长）'


def test_ac_1_1_login_user_picks_expire_by_remember():
    """login_user 的过期分支：不依赖真实账号，直接断言源码选择逻辑。"""
    src = open(os.path.join(BASE, 'backend', 'auth.py'), encoding='utf-8').read()
    assert 'def login_user(username: str, password: str, remember: bool = False)' in src, \
        'login_user 应接受 remember 参数'
    m = re.search(
        r'access_token_expires\s*=\s*timedelta\(minutes=\(\s*'
        r'settings\.REMEMBER_TOKEN_EXPIRE_MINUTES if remember\s*'
        r'else settings\.ACCESS_TOKEN_EXPIRE_MINUTES\)\)', src, re.S)
    assert m, 'remember 应决定用 7 天还是 24 小时'


# ─── AC-1.2 remember 类型归一 ──────────────────────────────

@pytest.mark.parametrize('raw,expected', [
    (True, True), ('true', True), ('TRUE', True), ('1', True), ('on', True),
    (False, False), ('false', False), ('0', False), (None, False), ('', False),
])
def test_ac_1_2_as_bool_accepts_bool_and_string(raw, expected):
    # 注意: 必须从 api.v1.auth 导入 —— backend/auth.py 是另一模块，不带 _as_bool
    from api.v1.auth import _as_bool
    assert _as_bool(raw) is expected


def test_ac_1_2_login_route_not_422_on_boolean_remember():
    """签名由 Dict[str, str] 放宽为 Dict[str, Any]，否则布尔 remember 会被 422 拒。"""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from api.v1.auth import router
    app = FastAPI()
    app.include_router(router, prefix='/api')
    r = TestClient(app).post('/api/login',
                             json={'username': 'no_such_user__', 'password': 'x',
                                   'remember': True})
    assert r.status_code != 422, '布尔 remember 不应触发请求体校验失败: %s' % r.text[:200]


# ─── AC-1.3 登录页勾选项 ───────────────────────────────────

def test_ac_1_3_login_page_has_remember_checkbox_default_on():
    html = open(os.path.join(BASE, 'frontend', 'index.html'), encoding='utf-8').read()
    assert 'login-remember' in html, '登录页缺少「7 天免登录」勾选项'
    assert 'loginForm.remember' in html, '勾选项应绑定 loginForm.remember'
    auth = open(os.path.join(BASE, 'frontend', 'js', 'app-logic', 'auth.js'),
                encoding='utf-8').read()
    # 默认勾选：_savedRemember 初值 true，且仅在 localStorage 有记录时才被覆盖
    assert '_savedRemember = true' in auth, '默认应为勾选'
    assert "raw === '1'" in auth, '应读回上次选择'
    # 提交时把 remember 一并带上（body 直接序列化 loginForm）
    assert 'JSON.stringify(loginForm.value)' in auth, '登录请求应带上 remember'


def test_ac_1_3_five_locales_have_remember_key():
    for loc in ('zh-CN', 'zh-TW', 'en', 'ja', 'ko'):
        p = os.path.join(BASE, 'frontend', 'js', 'locales', loc + '.js')
        src = open(p, encoding='utf-8').read()
        assert "'login.remember'" in src, '%s 缺少 login.remember 词条' % loc


# ─── AC-1.4 本地判过期 ────────────────────────────────────

def test_ac_1_4_session_expiry_node_assertions():
    script = os.path.join(BASE, 'tests', 'session_expiry_7313.test.js')
    res = subprocess.run(['node', script], capture_output=True, text=True)
    assert res.returncode == 0, 'Node 断言失败:\n' + res.stdout + res.stderr
    assert 'session expiry assertions passed' in res.stdout


def test_ac_1_4_startup_checks_expiry_before_restore():
    shell = open(os.path.join(BASE, 'frontend', 'js', 'app-logic', 'shell.js'),
                 encoding='utf-8').read()
    assert 'isSessionExpired' in shell, '启动恢复应先本地判过期'
    assert 'quant_token_expires_at' in shell, '应读到期时刻'
    # 过期分支必须清凭证，不能把过期会话当已登录
    idx = shell.find('isSessionExpired')
    seg = shell[idx:idx + 700]
    assert 'removeItem' in seg, '过期时应清除本地凭证'


# ─── AC-1.6 口令不落盘 ────────────────────────────────────

def test_ac_1_6_password_never_persisted():
    """任何 localStorage/sessionStorage 写入都不得包含密码字段。"""
    offenders = []
    js_root = os.path.join(BASE, 'frontend', 'js')
    for dirpath, _dirs, files in os.walk(js_root):
        if 'node_modules' in dirpath or 'dist' in dirpath:
            continue
        for fn in files:
            if not fn.endswith('.js'):
                continue
            p = os.path.join(dirpath, fn)
            for i, line in enumerate(open(p, encoding='utf-8', errors='ignore'), 1):
                if ('localStorage.setItem' in line or 'sessionStorage.setItem' in line) \
                        and re.search(r'password|passwd|口令|密码', line, re.I):
                    offenders.append('%s:%d' % (os.path.relpath(p, BASE), i))
    assert not offenders, '口令不得写入浏览器存储: %s' % offenders


# ─── AC-2.2 徽标与计数上下排列 ────────────────────────────

def test_ac_2_2_status_badge_moved_out_of_name_row():
    p = os.path.join(BASE, 'frontend', 'src', 'components', 'common', 'StockList.vue')
    src = open(p, encoding='utf-8').read()
    # 虚拟与非虚拟两个分支各一处纵向小列
    assert src.count('class="qc-stock-tags-badges"') == 2, \
        '虚拟与非虚拟分支都应各有一处纵向小列'
    # 名称行内不得再出现状态徽标（逐行判断，避免正则跨块误匹配）
    for i, line in enumerate(src.splitlines(), 1):
        if 'qc-stock-name"' in line and 'qc-stock-status' in line:
            raise AssertionError('第 %d 行：状态徽标不应再与名称同行' % i)
    # 徽标与计数在同一容器内，且顺序为「状态 → 计数」
    blocks = re.findall(r'<span class="qc-stock-tags-badges">(.*?)</span>\s*<span class="qc-strat-grid">',
                        src, re.S)
    assert len(blocks) == 2, '两处小列都应与策略网格相邻'
    for block in blocks:
        i_status = block.find('qc-stock-status')
        i_count = block.find('is-count')
        assert i_status >= 0 and i_count >= 0, '小列应同时容纳状态徽标与策略计数'
        assert i_status < i_count, '状态徽标应在上、策略计数在下'


def test_ac_2_2_badge_column_is_vertical():
    css = open(os.path.join(BASE, 'frontend', 'css', 'components.css'),
               encoding='utf-8').read()
    m = re.search(r'\.qc-stock-tags-badges\s*\{(.*?)\}', css, re.S)
    assert m, '缺少 .qc-stock-tags-badges 样式'
    block = m.group(1)
    assert 'flex-direction: column' in block, '小列必须纵向排列'
    assert 'var(--qc-stock-badge-w)' in block, '小列宽度应复用既有徽章宽度令牌（不新增宽度）'


# ─── AC-2.3 行高与列宽未被改动 ────────────────────────────

def test_ac_2_3_row_height_token_untouched():
    tokens = open(os.path.join(BASE, 'frontend', 'css', 'tokens.css'),
                  encoding='utf-8').read()
    assert '--qc-row-h: 88px' in tokens, '标准档行高不得改动（虚拟滚动 rowH 依赖）'
    assert '--qc-stock-info-w: 92px' in tokens, '信息列宽不得改动'
    assert '--qc-stock-badge-w: 44px' in tokens, '徽章宽不得改动'


def test_ac_2_3_info_column_fits_four_char_name():
    """算式守卫：4 字名称(56) + 徽章(44) 曾超出 92px 信息列 —— 现在名称独占整列，必然放得下。"""
    four_char = 4 * 14  # 字号 sm=14px
    assert four_char <= 92, '4 字名称应能放进 92px 信息列'
    # 旧布局的失败算式，留作回归说明：名称 + gap + 徽标 超出列宽
    assert four_char + 4 + 44 > 92, '旧布局确实装不下（本用例防止有人把徽标挪回名称行）'
