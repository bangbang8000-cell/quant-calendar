# 验收记录 — v7.39.0（界面与功能 13 项）

- 日期：2026-12-11
- 版本：v7.39.0（UI-FUNC）
- 依据：[PRD-v7.39-UI-FUNC.md](PRD-v7.39-UI-FUNC.md)、[DEV-PLAN-v7.39-UI-FUNC.md](DEV-PLAN-v7.39-UI-FUNC.md)、[TEST-PLAN-v7.39-UI-FUNC.md](TEST-PLAN-v7.39-UI-FUNC.md)
- 基线：v7.38（UI-R7）；本轮不改美林判定算法与既有 API 契约

## 1. 交付范围

| 需求 | 实现落点 | 状态 |
|---|---|---|
| FR-05 akshare 指数接口兼容 | 新增 `data_sources/_index_daily.py`（新接口优先/旧接口回退/列名归一）；3 处直调替换；`requirements.in` 下限 1.20.44；自检附升级提示 | 完成 |
| FR-07 AI 校验失败明细 | `system/view-part1.js` 表格改为 `# / 股票 / 日期 / 未匹配数值`，空值「—」 | 完成 |
| FR-02 美林预测段 | 斜纹 6px + 虚线阶段条 + 次级文字色 + 段内「预测」badge；live 段以 `merrillData.stage` 同源，不一致显示「数据未同步」 | 完成 |
| FR-03 择时矩阵缓存 | `timing_api.py` TTL 缓存（默认 24h，`TIMING_CACHE_TTL_HOURS=0` 关闭，`force_refresh` 强刷）；响应 `cached/cached_at/ttl_hours`；前端缓存标识 + 「重算」按钮 | 完成 |
| FR-09 短线日期列表缓存 | `/shortterm/dates/summary` 5 分钟缓存 + 抓取/复盘后失效 + `cached` 标识；前端 300s TTL、生成复盘后强制刷新 | 完成 |
| FR-01 概览四卡 | 栅格改内容驱动 + ≤1100px 2×2；提示文案 ≤6 字 + 单行省略 + title | 完成 |
| FR-13 行情卡 | 6+4 两行（今日 6 / 区间 4）；不可用即隐藏；`daily_data` 缺失只留一条空态条；换手率由 `daily_basic` 回填；指数弹窗 4 列固定栅格并去掉市值卡 | 完成 |
| FR-08 执行看板字号 | `qc-exec-board` 作用域四级字号 + 数值等宽 | 完成 |
| FR-04 主题色一行 | 6 列 × 24px 圆点 + 双环选中；≤768px 3 列 | 完成 |
| FR-06 页面热度半宽 | 并入 `usage-card-grid`，单列断点整行，排行容器滚动 | 完成 |
| FR-10 连板梯队语义色 | 按连板高度取 `--state-*-solid`，灰色仅表示无数据 | 完成 |
| FR-11 计数 chip | `.status-tab .count` 与 `.strategy-count` 同字号/字重/等宽数字/内边距/圆角 | 完成 |

## 2. 自动化验证

### 2.1 定向测试

```bash
cd backend && ../../.venv-ops/bin/python -m pytest ../tests/test_v739_ui_func.py -q
# 19 passed（FR-05 六条 + FR-07 一条 + FR-02 两条 + FR-03/09/01/13/08/04/06/10/11 静态契约）
```

同时通过的相关回归：`test_data_sources.py`、`test_data_sources_fetch.py`、`test_data_source_routing.py`、`test_shortterm_data_source.py`、`test_v66_quote_fmt.py`、`test_merrill_clock.py`、`test_merrill_timeline.py`、`test_ui_spacing_r7.py`、`test_r3_ui_polish.py`。

### 2.2 全量非 e2e

```bash
PATH=<node 22>:... PYTHONPATH=backend python -m pytest tests -q \
  --ignore=tests/e2e --ignore=tests/test_perf_gates.py
# 5325 passed, 3 skipped, 2 xfailed, 1 failed
```

- 唯一失败：`test_scan_anonymous_v5315` 需要本机 8001 端口有服务在跑（`Connection refused`），属测试宿主前置条件，非代码回归；手工启动服务后该接口返回 200。
- 未安装 Node 时同一批测试为 `5053 passed / 33 node-missing / 1 server-missing`，与本轮改动无关。
- 间距 4px 网格门禁：修复本轮新增的 2px 间距后通过（合规率回到 ≥98%）。
- `test_jobs_pause_v712::test_resume_pending_then_runs` 为既有时序偶发用例（连续 3 次运行 1 次失败），与本轮改动无关。
- 行为对拍基线已按本轮**有意**的公开面变更重建（`IndexDetailDialog` 去掉占位函数、`StockDetailDialog` 新增行情卡 computed），其余组件仅模板哈希变化。

### 2.3 门禁

```bash
python3 scripts/audit_ui.py --check          # ✓ 预算通过（裸 hex 0 处）
python3 scripts/bump_version.py --check      # ✓ APP_VERSION/README/HANDOVER/pkg = 7.39.0
python3 frontend/scripts/build_css.py        # ✓ app.css 由 12 个源文件重建
cd frontend && node node_modules/vite/bin/vite.js build   # ✓ dist 重建
```

## 3. 线上口径实测（本地直连数据源）

| 项 | 命令/接口 | 结果 |
|---|---|---|
| akshare 指数日线 | `fetch_index_daily('sh000001')` | 8782 行；列 `trade_date/open/high/low/close/vol`；末行 2026-12-10 收 3652.708 |
| 换手率回填源 | `data_source_manager.get_daily_basic('600519.SH')` | `turnover_rate=0.2318`、`total_mv=190702448.3958`（万元） |
| 行情日线字段 | `stock_manager.get_daily_data('600519.SH','2026-12-10')` | 已不含 `turnover_rate`（由详情接口回填，避免误请求不存在的字段） |

## 4. 人工视觉复核清单（验收时按 TEST-PLAN L4 执行）

- [ ] 概览四卡在 1280/1024/800/706/520 内容宽下不折行、2×2 等高
- [ ] 美林预测段斜纹对比明显、含「预测」badge，顶部阶段名与实色段一致（浅/深）
- [ ] 800px 个股弹窗行情区 ≤2 行、10 张卡、无孤卡、高度 ≤170px；内嵌双栏 ≤3 行
- [ ] 指数弹窗 4 列无半行空白、无市值卡
- [ ] 非交易日/停牌仅出现一条「当日行情不可用」空态条
- [ ] 主题色 6 档一行、24px 圆点、选中双环
- [ ] 页面热度卡与同排卡等宽（≥1024px）
- [ ] 连板梯队无纯灰柱（无数据除外），选中/未选中可区分
- [ ] 执行看板四类元素字号一致、数值等宽
- [ ] 择时雷达显示「缓存于 X 分钟前 / 实时计算」，点「重算」后变实时

> 截图归档目录：`docs/ui-audit/r8-v739/`（按 TEST-PLAN 补充浅色/深色、桌面/内嵌/移动三档）。

## 5. 回退

| 变更 | 方式 |
|---|---|
| 择时缓存 | `.env` 设 `TIMING_CACHE_TTL_HOURS=0` 重启 |
| akshare 封装 | 封装保留旧接口分支；必要时 revert 单文件 |
| 行情卡重排 | 模板与 `stockQuoteCards` 同批回退，无外部契约 |
| 视觉项（C 批） | 纯 CSS，可单独回退 |
