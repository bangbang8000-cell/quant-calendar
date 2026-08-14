# -*- coding: utf-8 -*-
"""
v3.16 (16.3 / FR-3.16.2, FR-3.16.8): 前端一致性回归测试
- qcState 导出清单无重复键
- watch(currentPage) 唯一（已合并）
- themes.js 收敛为纯数据模块（单一 applyTheme 实现收敛至 app-logic）
- apiFetch 不重复注入 Authorization（鉴权统一由全局拦截器负责）
"""
import os
import re

FRONTEND_JS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend", "js")


def _read(name: str) -> str:
    with open(os.path.join(FRONTEND_JS, name), encoding="utf-8") as f:
        return f.read()


def _extract_qcstate_keys(src: str) -> list:
    """提取 qcState 对象字面量的全部键（支持一行多键与 saveAiModels: saveAiVendors 别名）"""
    m = re.search(r"const qcState = \{([\s\S]*?)\n\s*\};[\s\S]*?return qcState", src)
    assert m, "qcState 块未找到"
    keys = []
    for line in m.group(1).split("\n"):
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        for seg in line.split(","):
            seg = seg.strip()
            if not seg:
                continue
            name = seg.split(":")[0].strip()
            if re.fullmatch(r"[A-Za-z_$][\w$]*", name):
                keys.append(name)
    return keys


def test_qcstate_no_duplicate_keys():
    """FR-3.16.2 (16.3): qcState 导出清单无重复键（后者覆盖前者的历史遗留已清除）"""
    keys = _extract_qcstate_keys(_read("app-logic.js"))
    seen = set()
    dups = [k for k in keys if k in seen or seen.add(k)]
    assert not dups, f"qcState 存在重复键: {dups}"


def test_qcstate_key_count_stable():
    """FR-3.16.2 (16.4): qcState 唯一键数量应为当前基线 410（16.4 移除已下沉的 stockKlineChart/indexKlineChart）"""
    keys = _extract_qcstate_keys(_read("app-logic.js"))
    assert len(set(keys)) == 410, f"qcState 唯一键数异常: {len(set(keys))} (期望 410)"


def test_watch_currentpage_single():
    """FR-3.16.2 (16.3): watch(currentPage) 仅一处（两处已合并为统一副作用编排）"""
    src = _read("app-logic.js")
    assert src.count("watch(currentPage") == 1, "watch(currentPage) 应合并为唯一"


def test_themes_module_data_only():
    """FR-3.16.2 (16.3): themes.js 收敛为纯主题数据模块（无 applyTheme/changeTheme 重复实现）"""
    src = _read("themes.js")
    assert "function applyTheme" not in src, "themes.js 不应再含 applyTheme 重复实现"
    assert "function changeTheme" not in src, "themes.js 不应再含 changeTheme 重复实现"
    assert "window.__quantModules.themes" in src


def test_apifetch_no_token_duplication():
    """FR-3.16.2 (16.3): apiFetch 不重复注入 Authorization（鉴权统一由 index.html 全局拦截器负责）"""
    src = _read("core.js")
    m = re.search(r"async function apiFetch[\s\S]*?^  \}\n", src, re.M)
    assert m, "apiFetch 函数未找到"
    assert "Authorization" not in m.group(0), "apiFetch 不应再重复拼接 Authorization"
