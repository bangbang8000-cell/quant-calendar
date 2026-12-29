// V4.3 (方案A) 构建入口: 按 index.html 原始 script 顺序副作用导入全部业务 JS
// 由 gen_mainjs.py 生成, 顺序改动需同步 index.html 与本题
// V6.0 (PRD-6.0 FR-6.0.7): 首行引入 globals.js — 挂载 window.Vue/window.ElementPlus
//   (npm 依赖替代原 CDN script), 业务模块执行前全局就绪

import './globals.js'
// v7.17 (FR-401): 全站数字/占位格式化层 — 无依赖, 须早于所有业务模块与组件
// (页面模板经 window.QuantFmt 取用; 缺失统一输出 '—', 消除 undefined/--/0.00 混排)
import '../js/fmt.js'
// v7.19 (FR-9): 策略研究术语中文映射（后端枚举不再原样透出）
import '../js/research-lexicon.js'
import '../js/themes.js'
import '../js/i18n.js'
import '../js/locales/zh-CN.js'
import '../js/locales/en.js'
import '../js/locales/ja.js'
import '../js/locales/ko.js'
import '../js/locales/zh-TW.js'
// v7.54 (FR-754-U01/U02): 文案表走 FR-752-A03 动态 import 懒加载通道, 不进首屏静态闭包。
// 消费方 (core/realtime/state-panel/i18n) 均运行期懒读, 时序安全。
Promise.all([
  import('../js/degraded-copy.js'),
  import('../js/state-copy.js'),
]).catch(function (e) { console.warn('[copy] 文案表懒加载失败', e); });
import '../js/pinyin.js'
import '../js/preferences.js'
import '../js/recent.js'
// 6.4.2 (FR-644): 产品事件埋点 — 引导/搜索/错误/空态行动 (须早于 onboarding.js 与状态面板)
import '../js/event-track.js'
// 6.4.3 (FR-648): 前端长任务观测 — 依赖 QuantEvents / QuantPerf
import '../js/perf-core.js'
import '../js/perf-observer.js'
// 6.4.4 (FR-650): AI 快捷问法与上下文带入 (供 ai-chat.js 使用)
import '../js/ai-quick-asks.js'
// 6.5.0 (FR-653): 导航 7→5 合并核心 — shell/lifecycle/runtime 漏斗依赖
import '../js/nav-merge-core.js'
import '../js/core.js'
// v7.11 (FR-7.11-0): 前端收口共用件 — 六个新域面板共用的取数/格式化/语义标签
import '../js/v711-shared.js'
// V6.1 (PRD-6.1 F8): 动态页签状态机纯函数 (挂载 __quantModules.tabsCore)
import '../js/tabs-core.js'
// V6.3 (PRD-6.3 F3/F4): 导航形态/页签开关状态机纯函数 (挂载 __quantModules.navModeCore)
import '../js/nav-mode-core.js'
import '../js/pattern-marks.js'   // v7.40: K线形态标注层（须早于 charts.js）
import '../js/charts.js'
import '../js/ai.js'
import '../js/system.js'
import '../js/users.js'
import '../js/ai-chat.js'
// 6.1.1 (A3): 可撤销操作注册栈 (破坏性操作 → 5s 撤销)
import '../js/undo-core.js'
// 6.1.1 (A4): 表单参数记忆 (按用户+表单+版本隔离)
import '../js/form-memory-core.js'
// 6.1.4 (D5): 会话恢复 (sessionStorage)
import '../js/session-restore-core.js'
// 6.1.3 (C4): PWA 安装引导条
import '../js/install-prompt.js'
// 6.1.4 (D3): 批量加入自选 (纯逻辑: import 文本构建 + 结果汇总)
import '../js/batch-add-core.js'
// 6.1.4 (D4): 右键菜单 (核心 + 全局组件)
import '../js/context-menu-core.js'
import '../js/components/context-menu.js'
// v7.25 FR-9: 研究域统一页面头组件
import '../js/components/page-head.js'
// 6.1.5 (E5): 请求竞态治理 (stale guard / dedupe / abort)
import '../js/request-core.js'
// v7.51 (FR-751-U01): 长等待分档反馈 — 核心逻辑 → 全局注册表/fetch 接线
import '../js/wait-feedback-core.js'
import '../js/wait-feedback-ui.js'
// v7.51 (FR-751-U01): qc-wait-feedback 组件（须在 state-panel 前注册，加载态插槽引用）
import '../js/components/wait-feedback.js'
// 6.1.7 (G5): 前端 state 域注册表 (theme/auth/prefs/ui/page 域化 + 快照对拍)
import '../js/state-registry-core.js'
import '../js/stock-pool.js'
// 6.3.0 (T-6.3.0.8): 自选/评估历史域分治片段 — 须先于 watchlist.js 加载（create(ctx) 装配）
import '../js/watchlist/history.js'
import '../js/watchlist/list.js'
import '../js/watchlist/analytics.js'
import '../js/watchlist/realtime.js'
import '../js/watchlist.js'
// v7.58: portfolio.js 仅 ai 域消费 — 移入 components/ai/lazy-entry.js（首屏预算 1.4MB）
import '../js/backtest-core.js'
import '../js/backtest.js'
import '../js/merrill.js'
import '../js/echarts-theme.js'
import '../js/components/sidebar.js'
// V6.0 (PRD-6.0): 导航组件 SFC 化 — 接管 qc-sidebar(覆盖旧组件) / qc-header / qc-subnav / qc-mobile-nav
// 注册: SFC 默认导出为对象字面量(plugin-vue 可靠合并 template render), import 后写入 __quantComponents
import SidebarV6 from './components/Sidebar.vue'
import HeaderV6 from './components/Header.vue'
import SubNavV6 from './components/SubNav.vue'
import MobileNavV6 from './components/MobileNav.vue'
// V6.2 (PRD-6.2 F5): 通用股票列表组件
import StockListV6 from './components/common/StockList.vue'
// V5.19 (F1): 通用双栏壳组件 (中栏列表 + 右栏详情工作区)
import DetailSplitV6 from './components/common/DetailSplit.vue'
// V6.3 (PRD-6.3 F4): toptab 形态 — Header 顶部二级横向标签
import TopTabsV6 from './components/TopTabs.vue'
// v6.4 (FR-6.4.5 / FR-6.4.2): 数据陈旧横幅 + 实时降级细条
import DataStaleBannerV6 from './components/DataStaleBanner.vue'
// 6.4.1 (FR-642b): 结论页陈旧护栏 — 置灰条(--bar) / 卡片角标(--badge)
import PageStaleBarV6 from './components/PageStaleBar.vue'
// V6.5 (PRD-6.5 F5): AppIcon 全局注册 — JS 模板(弹窗/页面组件)可直接用 <qc-icon>
import AppIconV6 from './components/common/AppIcon.vue'
// v7.29 (DS2 M2): 设计系统 2.0 组件契约 — 页面只引用契约组件, 不自造指标卡/表格/图表外壳
import PageShellV7 from './components/common/PageShell.vue'
import StatCardV7 from './components/common/StatCard.vue'
import DataTableV7 from './components/common/DataTable.vue'
import ChartCardV7 from './components/common/ChartCard.vue'
import FilterBarV7 from './components/common/FilterBar.vue'
import TaskProgressV7 from './components/common/TaskProgress.vue'
import DialogShellV7 from './components/common/DialogShell.vue'
AppIconV6.name = 'qc-icon'
if (!window.__quantComponents) window.__quantComponents = {}
window.__quantComponents.Sidebar = SidebarV6
window.__quantComponents.Header = HeaderV6
window.__quantComponents.SubNav = SubNavV6
window.__quantComponents.MobileNav = MobileNavV6
window.__quantComponents.StockList = StockListV6
window.__quantComponents.DetailSplit = DetailSplitV6
window.__quantComponents.TopTabs = TopTabsV6
window.__quantComponents.DataStaleBanner = DataStaleBannerV6
window.__quantComponents.PageStaleBar = PageStaleBarV6
window.__quantComponents.AppIcon = AppIconV6
window.__quantComponents.PageShell = PageShellV7
window.__quantComponents.StatCard = StatCardV7
window.__quantComponents.DataTable = DataTableV7
window.__quantComponents.ChartCard = ChartCardV7
window.__quantComponents.FilterBar = FilterBarV7
window.__quantComponents.TaskProgress = TaskProgressV7
window.__quantComponents.DialogShell = DialogShellV7
import '../js/components/global-header.js'
import '../js/components/calendar-page.js'
// 6.3.0 (T-6.3.0.7): 策略页模板分治 — 片段与装配须先于注册文件 (注册对象创建时即取 template 值)
import '../js/components/strategies/view-part1.js'
import '../js/components/strategies/view-part2.js'
import '../js/components/strategies/view.js'
import '../js/components/strategies-page.js'
// V6.9.4 (FIX): 页面组件静态预加载 — 与 calendar/strategies 一致, 消除懒加载注册时序导致
// 刷新/启动停留在懒加载页时组件未注册 → <component :is> 渲染为自定义元素 → 工作区空白
// v7.18 (FR-501): 系统页改为按域懒加载 —— 原静态 import 顺序已原样迁移至
// js/components/system/lazy-entry.js（片段先于装配、装配先于注册的约束不变），
// 由文件末尾 __lazyLoaders.system 动态加载。首屏不再携带本域 ~140KB 源码。
// v7.18 (FR-501): AI 页改为按域懒加载 —— 见 js/components/ai/lazy-entry.js
// v7.18 (FR-501): 研究页改为按域懒加载 —— 见 js/components/research/lazy-entry.js
// (该入口一并带上仅本域消费的 pattern-lab / marketplace-panel / param-lock-panel)
// v7.11 (FR-7.11): 六个新域前端入口 — 必须在页面模板装配后、app-logic 前静态导入
// (组件注册在 mount 时遍历 __quantComponents 完成, 静态导入可避免 <component :is> 空白)
import '../js/components/pattern-lab.js'
import '../js/components/marketplace-panel.js'
import '../js/components/param-lock-panel.js'
import '../js/components/exec-plans-panel.js'
import '../js/components/stock-report-panel.js'
// v7.18 (FR-501): 短线复盘页改为按域懒加载 —— 见 js/components/shortterm/lazy-entry.js
import '../js/virtual-list-core.js'
// 6.6 (T-6.6.1): 自选列表渲染策略纯函数（退化渲染/渲染守卫/组件门禁/诊断导出）
import '../js/watchlist-render-core.js'
// 6.6 (T-6.6.5/T-6.6.6/T-6.6.7): 实时行情 WS 生命周期纯函数（四态文案/退避/看门狗）
import '../js/realtime-lifecycle-core.js'
// v7.25 FR-6: 行情刷新状态机纯函数（阶段判定/刷新间隔/当日终值确认/模拟数据标识）
import '../js/market-refresh-core.js'
import '../js/components/virtual-list.js'
import '../js/mobile-gestures.js'
import '../js/state-panel-core.js'
// 6.4.2 (FR-646): 错误码人话映射 + 重试节流 (状态面板消费)
import '../js/error-map.js'
import '../js/components/state-panel.js'
// v7.18 (FR-901): 窄屏长表卡片降级容器
import '../js/components/qc-card-list.js'
// v7.18 (FR-1001): 表格骨架屏
import '../js/components/qc-skeleton.js'
// v7.11 (FR-7.11-1): 择时雷达 qc-timing-radar (v7.18 恢复: 文件名与注册名不一致导致审计误判死代码, strategies 页 view-part2 在用)
import '../js/components/overlay-radar.js'
import '../js/command-panel-core.js'
import '../js/onboarding-core.js'
import '../js/onboarding.js'
import '../js/empty-error.js'
import '../js/components/command-panel.js'
import '../js/components/dialogs/change-password.js'
import '../js/components/dialogs/shortcut-help.js'
import '../js/components/dialogs/tour.js'
import '../js/components/dialogs/menu-config.js'
import '../js/components/dialogs/add-group.js'
import '../js/components/dialogs/add-user.js'
import '../js/components/dialogs/batch-evaluate.js'
import '../js/components/dialogs/auto-evaluate.js'
// 6.1.2 (B3): 自选分组管理弹窗
import '../js/components/dialogs/watch-groups.js'
import '../js/components/dialogs/index-detail.js'
import '../js/components/dialogs/setup-wizard.js'
import '../js/components/dialogs/merrill-detail.js'
import '../js/components/dialogs/stock-detail.js'
// v7.18 (FR-501): history-record / focus-view 经 grep 确认仅 ai 域模板消费,
// 移入 js/components/ai/lazy-entry.js 随域加载; 原先重复的 focus-view import 一并消除。
import '../js/app-logic/data.js'
import '../js/app-logic/market.js'
import '../js/app-logic/ops.js'
import '../js/app-logic/nav.js'
import '../js/app-logic/keys.js'
import '../js/app-logic/auth.js'
import '../js/app-logic/watch.js'
import '../js/app-logic/lifecycle.js'
import '../js/app-logic/shell.js'
// v7.29: 研究任务客户端 (提交/轮询/取消) — 须早于 workspace.js (回测页消费)
import '../js/app-logic/research-jobs.js'
import '../js/app-logic/workspace.js'
import '../js/app-logic/detail.js'
import '../js/app-logic/runtime.js'
import '../js/app-logic.js'

// v7.18 (FR-501): 真正的按域懒加载 —— 每个域一个 chunk, 首次进入该域才下载。
// 关键约束 (V6.9.4 曾因违反此点退回静态 import):
//   刷新/启动停留在懒加载页时, 若组件未注册, <component :is> 解析失败 → 工作区空白。
// 三道防线:
//   1) lifecycle.js 启动恢复时先 await 对应 loader 再赋值 currentPage;
//   2) workspace.js pageComp 在组件未注册时返回 qc-lazy-fallback 占位(骨架), 而非组件名;
//   3) runtime.js __quantGoPage 加载完成后补注册 + lazyTick 触发 pageComp 重算。
// 同一路径的 import() 由 ES 模块缓存, 重复调用不会重复下载。
window.__lazyLoaders = {
  system: () => import('../js/components/system/lazy-entry.js'),
  ops: () => import('../js/components/system/lazy-entry.js'),   // V6.9.1-fix: 系统状态一级菜单复用 system-page 渲染
  ai: () => import('../js/components/ai/lazy-entry.js'),
  research: () => import('../js/components/research/lazy-entry.js'),
  shortterm: () => import('../js/components/shortterm/lazy-entry.js'),
};

// v7.18 (FR-501): 懒加载域未就绪时的整页占位 —— 复用四态面板的 loading 态(含 size=lg 最小高度),
// 使首帧表现为「骨架」而非空白。qc-state-panel 本身是静态组件, 不参与懒加载。
window.__quantComponents = window.__quantComponents || {};
window.__quantComponents.LazyFallback = {
  name: 'qc-lazy-fallback',
  template: '<qc-state-panel type="loading" size="lg"></qc-state-panel>',
};
