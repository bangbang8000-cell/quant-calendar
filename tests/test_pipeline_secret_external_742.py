"""FR-PF-Q04 (v7.42): pipeline_status.py 口令外置, 源码不含明文凭据.

背景 (memory/2026-12-14.md:150): 脚本把 GitLab 口令硬编码在
os.environ.get('QC_GITLAB_PASSWORD', '<明文>') 的默认值里, 进仓库历史.
本轮只做「源码外置」, 不改密/不重写历史 (改密属大师拍板的不可逆操作).

判据 (PRD FR-PF-Q04):
- 源码无明文口令字面量
- 无 QC_GITLAB_PASSWORD 环境变量时给出明确错误, 不静默用任何默认口令
- .env.example 有占位说明
"""
import os
import re
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SCRIPT = os.path.join(ROOT, 'scripts', 'gitlab', 'pipeline_status.py')
EXAMPLE = os.path.join(ROOT, '.env.example')


def test_no_hardcoded_password_literal():
    """源码不含明文口令默认值 (匹配 get(..., '字面量') 形式)."""
    with open(SCRIPT, encoding='utf-8') as f:
        src = f.read()
    # 排除以 QC_GITLAB_PASSWORD 为键的环境读取; 断言 get 的第二参数不再是非空字符串字面量
    pat = re.compile(r"os\.environ\.get\(\s*['\"]QC_GITLAB_PASSWORD['\"]\s*,\s*['\"][^'\"]+['\"]\s*\)")
    assert not pat.search(src), "QC_GITLAB_PASSWORD 不得有明文默认值"


def test_no_known_secret_string():
    """源码不含历史口令子串 (防止换了个写法又写进去)."""
    with open(SCRIPT, encoding='utf-8') as f:
        src = f.read()
    assert 'mfkipkhgef' not in src, "源码出现历史明文口令"


def test_missing_password_raises_clear_error(monkeypatch):
    """未配置口令时 _password() 抛 SystemExit 且消息含 QC_GITLAB_PASSWORD.

    模块 import 时 load_dotenv 会把本地 .env 注入 os.environ, 故在 reload 之后
    再 delenv, 直接测 _password() (session 的前置), 避免触网.
    """
    sys.path.insert(0, os.path.join(ROOT, 'scripts', 'gitlab'))
    import importlib

    import pipeline_status
    importlib.reload(pipeline_status)
    monkeypatch.delenv('QC_GITLAB_PASSWORD', raising=False)
    with pytest.raises(SystemExit) as ei:
        pipeline_status._password()
    msg = str(ei.value)
    assert 'QC_GITLAB_PASSWORD' in msg, f"错误信息应指明缺失变量: {msg}"


def test_env_example_no_gitlab_vars():
    """.env.example 不放 QC_GITLAB_* 变量 —— 应用 Settings 为 extra_forbidden,
    加进去会让 config.Settings() 报 ValidationError (v7.42 实测踩过的坑)."""
    with open(EXAMPLE, encoding='utf-8') as f:
        txt = f.read()
    # 允许出现"不要放在本文件"的说明文字, 但不得有实际的 KEY= 赋值行
    assign = [ln for ln in txt.splitlines()
              if ln.startswith('QC_GITLAB_') and '=' in ln]
    assert not assign, f".env.example 不得有 QC_GITLAB 赋值行: {assign}"
    assert 'mfkipkhgef' not in txt, ".env.example 不得含真实口令"


def test_pipeline_env_file_is_gitignored():
    """专用口令文件不得被 git 跟踪 (gitignore 生效)."""
    import subprocess
    r = subprocess.run(
        ['git', 'check-ignore', 'scripts/gitlab/.pipeline.env'],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert r.returncode == 0, "scripts/gitlab/.pipeline.env 必须被 gitignore"


def test_app_settings_loads_clean():
    """应用 Settings 能干净加载 —— 未被 GitLab 变量污染 (回归守卫)."""
    import sys
    sys.path.insert(0, os.path.join(ROOT, 'backend'))
    import config  # noqa: F401
    assert True  # 能 import 即通过; 若 .env 有多余变量会抛 ValidationError
