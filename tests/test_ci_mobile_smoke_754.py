# -*- coding: utf-8 -*-
"""
FR-754-U04 (P2): 移动端冒烟常态化 —— 先红后绿门禁。

本版只加 CI job + continue-on-error 观察开关 (连续两个中版本无 FAIL 后再去掉开关)。
pytest 静态校验 CI 契约与 mobile_smoke.py 的 M-01~M-08 / 375px / 0 pageerror 判据。
"""
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(rel):
    with open(os.path.join(BASE, rel), encoding="utf-8") as f:
        return f.read()


def test_ci_has_mobile_smoke_job_with_observe_switch():
    ci = _read(".github/workflows/ci.yml")
    m = re.search(r"^  mobile-smoke:\n(.*?)(?=^  [\w-]+:|\Z)", ci, re.M | re.S)
    assert m, "ci.yml 缺 mobile-smoke job"
    job = m.group(1)
    assert "continue-on-error: true" in job, "本版必须先 continue-on-error 观察两版"
    assert "tests/e2e/mobile_smoke.py" in job, "job 未运行 mobile_smoke.py"
    assert "M-01" in job and "M-08" in job, "job 未声明 M-01~M-08 覆盖范围"


def test_mobile_smoke_script_keeps_eight_checks_and_thresholds():
    src = _read("tests/e2e/mobile_smoke.py")
    for i in range(1, 9):
        assert ("M-%02d" % i) in src, "mobile_smoke.py 缺 M-%02d" % i
    assert "375" in src, "缺 375px 视口"
    assert "scrollWidth" in src, "缺 scrollWidth 判据"
    assert "pageerror" in src, "缺 0 pageerror 判据"


def test_observe_switch_not_removed_prematurely():
    """判据②: 连续两个中版本无 FAIL 前不得去掉开关 —— 本版必须保留。"""
    ci = _read(".github/workflows/ci.yml")
    m = re.search(r"^  mobile-smoke:\n(.*?)(?=^  [\w-]+:|\Z)", ci, re.M | re.S)
    assert m
    assert "continue-on-error: true" in m.group(1)
