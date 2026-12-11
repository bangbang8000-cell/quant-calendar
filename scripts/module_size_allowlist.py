# -*- coding: utf-8 -*-
"""超限模块「待拆分」登记表 —— 单一来源 (v7.31)。

背景: 同一份「哪些文件超行数是可接受的」判断曾被两处各写一遍 ——
``tests/test_module_size_630.py`` 与 ``scripts/five_dim_audit.py::check_e1``。
两处口径一旦漂移，就会出现"测试绿、五维红"或反之的假象，故抽到本模块。

消费方:
  - tests/test_module_size_630.py（前端 js + 后端 py 全量扫描门禁）
  - scripts/five_dim_audit.py  E1「模块体积」（仅后端）

纪律:
  1. 超限文件必须在此登记并挂**拆分任务号**；
  2. 拆分完成后**必须移除条目** —— 两处门禁随即恢复「不得再超限」（反向门禁）；
  3. 新增条目要写明"为什么这一版允许它超限"，不接受"暂时这样"。
"""

LIMIT = 700

# 相对仓库根的 posix 路径 -> 承接该文件的拆分任务号
PENDING_SPLIT = {
    # v7.14: 研究页新增锚点导航/运行明细/异步轮询后超限, 待拆任务 v7.15-T1
    # (按「视图/状态/取数」三段拆分)
    'frontend/js/components/research-page.js': 'v7.15-T1',
    # v7.18: 涨停池分页+窄屏卡片降级 (FR-1002) 后超限, 待拆任务 v7.18-T1
    'frontend/js/components/shortterm-page.js': 'v7.18-T1',
    # v7.29: 回测页新增多选批量/任务进度/日期自动后超限, 待拆任务 v7.29-T1
    # (按「视图/状态/取数」三段拆分: 回测取数+轮询可独立成 workspace-backtest.js)
    'frontend/js/app-logic/workspace.js': 'v7.29-T1',
    # v7.39: FR-13 行情卡 6+4 重排（卡片计算/空态/区间合并）后 stock-detail.js 达 740 行;
    # 待拆任务 v7.40-T1: 把行情卡计算与因子/绩效面板拆到 dialogs/stock-detail-panels.js
    'frontend/js/components/dialogs/stock-detail.js': 'v7.40-T1',
    # v7.31: A 线计算口径修复使 backend/backtest.py(798) 与 backend/factor_ic.py(707) 超限；
    # v7.32-T1 已完成拆分并**按纪律移除条目**（反向门禁生效，两文件不得再超 700 行）：
    #   backtest.py     → backtest_metrics.py（纯指标） + backtest_loader.py（取数/区间解析）
    #   factor_ic.py    → factor_ic_windows.py（窗口级 IC 统计 + 多重检验）
    # 若将来再度超限，请重新登记并写清"为什么这一版允许它超限"。
}
