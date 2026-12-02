#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""短线 AI 复盘接线门禁 (7.27.0 修复)

历史缺陷 (2026-11-30 日志实证, 每天 16:05 一次):
    WARNING shortterm.analysts - 分析师 capital/theme/dragon_tiger/leader 失败:
            'AIEvalMixin' object has no attribute 'get_enabled_models'

根因: ``api/v1/shortterm.py`` 的 ``_build_llm_invoke()`` 直接 ``AIEvalMixin()``,
而 ``generate_review`` 内部走 ``self.get_enabled_models()`` —— 该方法定义在
``ai_eval/_models.py`` 的 ``AIModelsMixin``, 只有聚合类
``AIEvaluator(AIHistoryMixin, AIEvalMixin, AIModelsMixin, AIEvalBase)`` 才具备。
于是每次调用必 AttributeError, 被 ``run_analyst`` 吞成「⚠️ 失败已跳过」,
5 个短线分析师全体降级, 研判只剩裁判环节。
"""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)


def test_build_llm_invoke_uses_composed_evaluator(monkeypatch):
    """invoke 必须落在聚合实例上: 打桩 generate_review 后应原样返回, 不得 AttributeError"""
    import ai_evaluator as ai_mod
    from api.v1 import shortterm

    monkeypatch.setattr(ai_mod.ai_evaluator, "generate_review",
                        lambda *a, **k: "复盘OK", raising=False)
    invoke = shortterm._build_llm_invoke()
    assert invoke is not None, "AI 已配置时应返回可调用对象"
    assert invoke("测试提示") == "复盘OK", (
        "invoke 必须调用 AIEvaluator(含 AIModelsMixin) 的 generate_review；"
        "裸 AIEvalMixin 会在 get_enabled_models 处 AttributeError"
    )


def test_empty_ai_result_raises_so_caller_can_degrade(monkeypatch):
    """AI 返回空串时 invoke 应抛错(调用方据此降级), 与旧行为保持一致"""
    import ai_evaluator as ai_mod
    from api.v1 import shortterm

    monkeypatch.setattr(ai_mod.ai_evaluator, "generate_review",
                        lambda *a, **k: "", raising=False)
    invoke = shortterm._build_llm_invoke()
    assert invoke is not None
    with pytest.raises(RuntimeError):
        invoke("测试提示")


def test_no_bare_mixin_instantiation_in_shortterm():
    """静态守护: 不得再实例化裸 Mixin（其 MRO 不含 AIModelsMixin）

    用 AST 判定而非字符串包含: docstring/注释里提到 ``AIEvalMixin()`` 属说明文字,
    只有真正的调用表达式才算回归。
    """
    import ast

    path = os.path.join(BACKEND, "api", "v1", "shortterm.py")
    with open(path, encoding="utf-8") as f:
        src = f.read()
    tree = ast.parse(src)
    bare = [n.func.id for n in ast.walk(tree)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
            and n.func.id in {"AIEvalMixin", "AIEvalCoreMixin", "AIModelsMixin"}]
    assert not bare, f"不得实例化裸 Mixin(缺 get_enabled_models): {bare}; 请用 ai_evaluator 单例"
    assert "from ai_evaluator import ai_evaluator" in src
