# -*- coding: utf-8 -*-
"""v7.58 前端帧消费/状态/重连/store 测试的 pytest 入口 (TC-758-A/B/C + TC-759-F01/F03)。"""
import os
import subprocess

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST_JS = os.path.join(BASE, "tests", "realtime_frames_consumer.test.js")


def test_realtime_frames_consumer_node_suite():
    proc = subprocess.run(["node", TEST_JS], capture_output=True, text=True,
                          timeout=90, cwd=BASE)
    assert proc.returncode == 0, (
        "realtime_frames_consumer.test.js 失败：\n"
        f"--- stdout ---\n{proc.stdout}\n--- stderr ---\n{proc.stderr}"
    )
    assert "failed" not in (proc.stdout or "").splitlines()[-1]
