<script>
// V6.0 (PRD-6.0 FR-6.0.2): 顶部 Header SFC — 三区布局
// 左: 折叠/汉堡 + 面包屑 | 中: 全局搜索 | 右: 通知/主题/用户菜单
// 二级 Tab 已迁出至 SubNav; 日历操作区经 SubNav 渲染 (页面级)
// 对象字面量导出, 注册由 main.js 完成
import { inject, ref, computed, onMounted, onUnmounted } from 'vue'
import AppIcon from './common/AppIcon.vue'

export default {
  name: 'qc-header',
  components: { AppIcon },
  setup() {
    const state = inject('qcState')
    if (!state) return {}
    const showUserMenu = ref(false)
    // V6.9.5 (FIX): qcState 为 ref 容器, 模板内 state.currentUser.role 无法自动解包 —
    // 统一经 computed 解包, 否则头像/角色判断(admin 向导项)全部失效
    const currentUser = computed(() => (state.currentUser && state.currentUser.value) || null)
    // V6.3 (PRD-6.3 F4): 导航形态 (动态页签 V6.4 已移除, 面包屑仅 tree 形态展示)
    const navMode = computed(() => (state.navMode && state.navMode.value) || 'subnav')
    // V6.7.1 (PRD F-6.7.9 / OBS-4): toptab 形态无子页时 Header 左区兜底显示当前页名
    // 6.5.2 (FR-653): 一级合并后 currentPage 为内部旧键, 须按 activePages 反查 (与 TopTabs 一致)
    const hasToptabs = computed(() => {
      const page = state.currentPage && state.currentPage.value
      const sub = (state.currentSubPage && state.currentSubPage.value) || ''
      const list = (state.menus && state.menus.value) || []
      // v7.28.1: 成员级判定优先 (共识榜 page=strategies 归属 calendar), 旧逻辑仅兜底
      const NC = window.QuantNavMerge
      const key = (NC && typeof NC.activePrimary === 'function') ? NC.activePrimary(page, sub) : null
      const menu = list.find((m) => key && m.key === key)
        || list.find((m) => (m.activePages || [m.key]).indexOf(page) >= 0)
      return !!(menu && menu.members && menu.members.length)
    })
    // V6.4 (PRD-6.4): 面包屑 — 树状一二级菜单形态展示「一级 / 二级」
    //   subnav/toptab 形态不展示 (中栏标题 / 顶部二级标签已承担位置指示)
    const crumbRoot = computed(() => {
      const page = state.currentPage && state.currentPage.value
      const name = state.currentPageName && state.currentPageName.value
      if (name) return name
      const menu = (state.menus && state.menus.value || []).find((m) => m.key === page)
      return (menu && menu.name) || page || ''
    })
    const crumbSub = computed(() => {
      const sp = state.currentSubPage && state.currentSubPage.value
      return (sp && state.subPageNames && state.subPageNames[sp]) || sp || ''
    })
    // V6.2 (PRD-6.2 F6): 移动端「当前二级」下拉 (桌面隐藏)
    const isMobile = ref(typeof window !== 'undefined' ? window.innerWidth < 768 : false)
    function _onResize() { isMobile.value = window.innerWidth < 768 }
    onMounted(() => window.addEventListener('resize', _onResize))
    onUnmounted(() => window.removeEventListener('resize', _onResize))
    const openSubnavPicker = ref(false)
    const currentSubLabel = computed(() => {
      const sp = state.currentSubPage && state.currentSubPage.value
      return (sp && state.subPageNames && state.subPageNames[sp]) || sp || ''
    })
    const subnavOptions = computed(() => {
      const page = state.currentPage && state.currentPage.value
      const sub = (state.currentSubPage && state.currentSubPage.value) || ''
      const list = (state.menus && state.menus.value) || []
      const NC = window.QuantNavMerge
      const key = (NC && typeof NC.activePrimary === 'function') ? NC.activePrimary(page, sub) : null
      const menu = list.find((m) => key && m.key === key) || list.find((m) => m.key === page)
      return (menu && menu.subPages || []).map((sp) => ({
        key: sp,
        label: (state.subPageNames && state.subPageNames[sp]) || sp,
      }))
    })
    function toggleSubnavPicker() { openSubnavPicker.value = !openSubnavPicker.value }
    function closeSubnavPicker() { openSubnavPicker.value = false }
    function pickSubnav(sp) {
      openSubnavPicker.value = false
      if (state.activateTab) state.activateTab(state.currentPage.value, sp)
    }

    const isDark = computed(() => (state.currentTheme && state.currentTheme.value) === 'dark')
    // V6.7.1 (PRD F-6.7.1): 导航形态快速切换 (桌面 Header 右侧, 配置页仍有完整入口)
    const openNavModeMenu = ref(false)
    const NAV_MODES = [
      { value: 'subnav', label: '中栏二级', desc: '左侧一级 + 中栏常驻二级' },
      { value: 'tree', label: '侧栏树状', desc: '二级直接展开在侧栏内' },
      { value: 'toptab', label: '顶部二级标签', desc: '二级以横排标签置于头部' },
    ]
    const navModeLabel = computed(() => {
      const m = NAV_MODES.find((x) => x.value === navMode.value)
      return (m && m.label) || navMode.value
    })
    function toggleNavModeMenu() { openNavModeMenu.value = !openNavModeMenu.value }
    function closeNavModeMenu() { openNavModeMenu.value = false }
    function pickNavMode(v) {
      openNavModeMenu.value = false
      if (state.setNavMode) state.setNavMode(v)
    }
    // v-model 需可赋值变量 (可选链不可直接赋值)
    const searchQuery = computed({
      get: () => (state.searchQuery && state.searchQuery.value) || '',
      set: (v) => { if (state.searchQuery) state.searchQuery.value = v },
    })
    // V6.1 (PRD-6.1 F5): 明/暗模式快捷切换 (保留当前主题色)
    // V6.9.3 (F4): 通知铃铛面板 — 最近投递历史
    const openBellMenu = ref(false)
    const notifItems = ref([])
    const notifLoading = ref(false)
    const notifError = ref(false)
    function authHeaders() {
      const t = localStorage.getItem('quant_token') || ''
      return t ? { 'Authorization': 'Bearer ' + t, 'Content-Type': 'application/json' }
               : { 'Content-Type': 'application/json' }
    }
    async function loadNotifications() {
      notifLoading.value = true
      notifError.value = false
      try {
        const res = await fetch('/api/alerts/history?limit=8', { headers: authHeaders() })
        const data = await res.json()
        if (data && data.success) notifItems.value = data.history || []
        else notifItems.value = []
      } catch (e) {
        notifError.value = true
        notifItems.value = []
      } finally {
        notifLoading.value = false
      }
    }
    function toggleBell() {
      openBellMenu.value = !openBellMenu.value
      if (openBellMenu.value) loadNotifications()
    }
    function closeBell() { openBellMenu.value = false }
    // v7.29.2: 页面级提醒（沿用持仓/数据缺口等）并入通知面板，避免常驻占用工作区
    const pageNotices = computed(() => (state.pageNotices && state.pageNotices.value) || [])
    function goNotificationCenter() {
      openBellMenu.value = false
      if (state.activateTab) state.activateTab('system', 'notification')
    }
    // V6.9.3 (F6): 主题按钮 → 主题面板 (模式 + 6 色板 + 自定义 slider)
    const openThemeMenu = ref(false)
    // V6.11: fallback 色板与 app-logic 对齐 (含 -1 中性无色相档)
    const themeHues = (state.themeHues) || [45, 220, 0, 140, 270, 320, 180, 25, 250, -1]
    // V6.11 (用户需求5): 色相 0(红) 与 -1(中性) 都是合法值但 falsy —— 原 `|| 45` 会把红色
    // 显示成金色(勾选/滑杆/自定义度数全错)。改用 Number.isFinite 判定。
    const themeHue = computed(() => {
      const v = state.themeHue && state.themeHue.value
      return Number.isFinite(v) ? v : 45
    })
    const themeMode = computed(() => (state.themeMode && state.themeMode.value) || 'system')
    // V5.12.0 (FR-5.12.1.2): 信息密度三档 (面板已硬编码中文标签, 此处保持一致, 不新增 i18n key)
    const DENSITY_MODES = [
      { k: 'compact', n: '紧凑' },
      { k: 'comfortable', n: '标准' },
      { k: 'spacious', n: '宽松' },
    ]
    const density = computed(() => (state.density && state.density.value) || 'comfortable')
    function pickDensity(v) { if (state.changeDensity) state.changeDensity(v) }
    function hueColor(h) { return state.hueColor ? state.hueColor(h) : 'hsl(' + h + ', 75%, 42%)' }
    // V6.11: 名称兜底改为可读中文 (原回退成数字字符串)
    const HUE_FALLBACK_NAMES = { 45: '金色', 220: '蓝色', 0: '红色', 140: '绿色', 270: '紫色', 320: '粉色', '-1': '中性' }
    function hueName(h) { return state.hueName ? state.hueName(h) : (HUE_FALLBACK_NAMES[h] || ('自定义 ' + h)) }
    function toggleThemeMenu() { openThemeMenu.value = !openThemeMenu.value }
    function closeThemeMenu() { openThemeMenu.value = false }
    function pickThemeMode(m) { if (state.changeThemeMode) state.changeThemeMode(m) }
    function pickThemeHue(h) { if (state.changeThemeHue) state.changeThemeHue(h) }
    // 兼容旧引用 (旧亮暗快捷切换保留语义: 切换模式)
    function toggleThemeQuick() {
      if (!state.changeThemeMode) return
      state.changeThemeMode(isDark.value ? 'light' : 'dark')
    }
    function toggleSidebar() {
      if (window.innerWidth < 768) {
        // 移动端: 触发抽屉
        window.dispatchEvent(new CustomEvent('qc:drawer', { detail: { open: true } }))
        return
      }
      if (state.sidebarCollapsed) state.sidebarCollapsed.value = !state.sidebarCollapsed.value
      try {
        localStorage.setItem('sidebar_collapsed', state.sidebarCollapsed.value ? '1' : '0')
      } catch (e) {}
    }
    function openUserMenu() { showUserMenu.value = !showUserMenu.value }
    function closeUserMenu() { showUserMenu.value = false }
    function menuItem(fn) { return () => { closeUserMenu(); if (fn) fn() } }
    function handleLogout() { closeUserMenu(); if (state.handleLogout) state.handleLogout() }

    // v5.18 (F1): 非交易日全局提示条
    const marketData = computed(() => (state.marketData && state.marketData.value) || {})
    const bannerDismissed = ref((typeof window !== 'undefined' && localStorage.getItem('qc.hideNonTradingBanner') === '1'))
    const dismissBanner = () => { bannerDismissed.value = true; try { localStorage.setItem('qc.hideNonTradingBanner','1') } catch(e) {} }
    // v7.17 (FR-202 / D-05): 搜索框默认收为图标态 —— 原来固定占 300px, 把二级标签区压到只剩 500px,
    // 1440px 下 7 个标签只能显示 4 个其余进「更多」。聚焦即展开 (Ctrl+K 同样触发), 失焦且无输入时收起。
    const searchExpanded = ref(false)
    function onSearchFocus() { searchExpanded.value = true }
    function onSearchBlur() {
      if (!searchQuery.value) searchExpanded.value = false
    }
    return {
      marketData, bannerDismissed, dismissBanner,
      state, showUserMenu, currentUser, isDark, searchQuery, navMode, crumbRoot, crumbSub, hasToptabs,
      searchExpanded, onSearchFocus, onSearchBlur,
      toggleThemeQuick, toggleSidebar, openUserMenu, closeUserMenu, menuItem, handleLogout,
      // V6.9.3 (F4): 通知铃铛面板
      openBellMenu, notifItems, notifLoading, notifError, toggleBell, closeBell, goNotificationCenter,
      pageNotices,
      // V6.9.3 (F6): 主题面板
      openThemeMenu, themeHues, themeHue, themeMode, hueColor, hueName,
      toggleThemeMenu, closeThemeMenu, pickThemeMode, pickThemeHue,
      DENSITY_MODES, density, pickDensity,
      // V6.7.1 (PRD F-6.7.1): 导航形态快速切换
      openNavModeMenu, NAV_MODES, navModeLabel, toggleNavModeMenu, closeNavModeMenu, pickNavMode,
      // V6.2 (PRD-6.2 F6): 移动端二级下拉
      isMobile, openSubnavPicker, currentSubLabel, subnavOptions,
      toggleSubnavPicker, closeSubnavPicker, pickSubnav,
    }
  },
}
</script>

<template>
  <div class="qc-header-wrap">
  <!-- 6.5.5: 数据陈旧/实时降级提示已移入通知铃铛面板 (顶栏不再常驻占位) -->
  <!-- v5.18 (F1): 非交易日全局提示条 -->
  <div v-if="marketData && marketData.is_trading_day === false && !bannerDismissed" class="non-trading-banner" role="status">
    <AppIcon name="alert-triangle" :size="14" />
    <span>今日非交易日 · 当前展示最近交易日历史数据</span>
    <button class="non-trading-banner-close" @click="dismissBanner" aria-label="关闭提示">×</button>
  </div>
  <header class="qc-header">
    <!-- 6.2.0 (F6): 页面大纲 — 可视隐藏, 屏幕阅读器可读。
         v7.17 (FR-201 / D-06): 由 h1 改为 p —— 页面语义 h1 已统一到 .qc-page-head,
         此处再放 h1 会让每页出现两个一级标题 (测试 TC-07 断言 h1 数量 = 1)。 -->
    <p class="visually-hidden">{{ crumbRoot || '量化日历' }}</p>
    <div class="qc-header-left">
      <button class="qc-icon-btn" :aria-label="state.sidebarCollapsed?.value ? '展开侧边栏' : '折叠侧边栏'" @click="toggleSidebar">
        <AppIcon name="menu" :size="20" />
      </button>
      <!-- V6.2 (PRD-6.2 F6): 移动端「当前二级」下拉 (桌面隐藏) -->
      <div v-if="isMobile" class="qc-header-subnav" v-click-outside="closeSubnavPicker">
        <button class="qc-subnav-picker" :aria-expanded="openSubnavPicker" @click="toggleSubnavPicker">
          <span class="qc-subnav-picker-label">{{ currentSubLabel || '二级' }}</span>
          <AppIcon name="chevron-down" :size="14" />
        </button>
        <div v-if="openSubnavPicker" class="qc-subnav-picker-menu" role="menu">
          <div
            v-for="opt in subnavOptions" :key="opt.key"
            class="qc-subnav-picker-item" :class="{ 'is-active': opt.key === (state.currentSubPage && state.currentSubPage.value) }"
            role="menuitem" @click="pickSubnav(opt.key)"
          >
            {{ opt.label }}
          </div>
        </div>
      </div>
      <!-- V6.4 (PRD-6.4): 面包屑 — 树状一二级菜单形态展示 (V6.2 动态页签已移除)
           subnav/toptab 形态不展示: 中栏标题与顶部二级标签已承载位置指示 -->
      <div v-if="navMode === 'tree' && !isMobile" class="qc-header-crumbs" aria-label="面包屑">
        <span class="qc-crumb qc-crumb-root">{{ crumbRoot }}</span>
        <template v-if="crumbSub">
          <span class="qc-crumb-sep" aria-hidden="true">/</span>
          <span class="qc-crumb qc-crumb-sub">{{ crumbSub }}</span>
        </template>
      </div>
      <!-- V6.3 (PRD-6.3 F4): toptab 形态 — 顶部二级横向标签 (点击走 openTab, 承担页签定位)
           M5.1: 移动端隐藏, 由二级下拉 picker 承担 (窄屏横向标签过挤)
           V6.7.1 (F-6.7.9 / OBS-4): 无子页时兜底显示当前页名 -->
      <template v-if="navMode === 'toptab' && !isMobile">
        <qc-top-tabs v-if="hasToptabs"></qc-top-tabs>
        <span v-else class="qc-crumb qc-crumb-root">{{ crumbRoot }}</span>
      </template>
    </div>

    <div class="qc-header-center" :class="{ 'is-collapsed': !searchExpanded }">
      <el-autocomplete
        class="qc-header-search"
        v-model="searchQuery"
        :fetch-suggestions="state.searchStocks"
        :placeholder="state.t('common.searchPlaceholder')"
        :trigger-on-focus="false"
        clearable
        size="small"
        @select="state.onSearchSelect"
        @focus="onSearchFocus"
        @blur="onSearchBlur"
      >
        <template #prefix>
          <AppIcon name="search" :size="16" class="qc-header-search-icon" />
        </template>
        <!-- V6.2 (PRD-6.2 F3): Ctrl+K 内置为 suffix, 不再外置独立 span -->
        <template #suffix>
          <span class="qc-header-search-kbd">Ctrl+K</span>
        </template>
        <template #default="slotProps">
          <span>{{ slotProps?.item?.icon }} {{ slotProps?.item?.label || slotProps?.item?.name }}</span>
          <span class="qc-search-sublabel" v-if="slotProps?.item?.subLabel">{{ slotProps?.item?.subLabel }}</span>
        </template>
      </el-autocomplete>
    </div>

    <div class="qc-header-right">
      <!-- V6.9.3 (F4): 通知铃铛 → 面板 (最近投递历史) -->
      <div class="qc-hdr-pop" v-click-outside="closeBell">
        <button class="qc-icon-btn qc-has-dot" aria-label="通知" :aria-expanded="openBellMenu" @click="toggleBell">
          <AppIcon name="bell" :size="20" />
        </button>
        <div v-if="openBellMenu" class="qc-header-popover qc-bell-panel" role="dialog" aria-label="通知面板">
          <div class="qc-bell-header">通知</div>
          <!-- 6.5.5: 数据陈旧横幅 + 实时报价降级细条 (日期/天数来自 /api/reliability/freshness) -->
          <qc-data-stale-banner></qc-data-stale-banner>
          <!-- v7.29.2: 页面提醒（如日历沿用持仓/数据缺口）— 只进通知，不占工作区 -->
          <div v-if="pageNotices.length" class="qc-bell-page-notices">
            <div class="qc-bell-section-label">页面提醒</div>
            <div v-for="n in pageNotices" :key="n.id" class="qc-bell-item" :class="{ 'is-warn': n.level === 'warning' }">
              <div class="qc-bell-item-title">{{ n.title }}</div>
              <div v-if="n.desc" class="qc-bell-item-meta">{{ n.desc }}</div>
            </div>
          </div>
          <div v-if="notifLoading" class="qc-bell-state">加载中...</div>
          <div v-else-if="notifError" class="qc-bell-state">加载失败</div>
          <div v-else-if="!notifItems.length" class="qc-bell-state">暂无通知</div>
          <div v-else class="qc-bell-list">
            <div v-for="(n, i) in notifItems" :key="n.id || i" class="qc-bell-item" :class="{ 'is-fail': n.ok === 0 }">
              <div class="qc-bell-item-title">{{ n.title || n.event_type || '事件' }}</div>
              <!-- v7.27 (FR-7): 系统级通知(夜间0行/补齐失败)展示正文 -->
              <div v-if="n.channel === 'system' && n.error" class="qc-bell-item-meta">{{ n.error }}</div>
              <div class="qc-bell-item-meta">{{ n.channel || '' }}<span v-if="n.recipient"> · {{ n.recipient }}</span><span class="qc-bell-item-time">{{ n.created_at || '' }}</span></div>
            </div>
          </div>
          <button class="qc-bell-footer" @click="goNotificationCenter">前往通知中心 →</button>
        </div>
      </div>
      <!-- V6.9.3 (F6): 主题按钮 → 主题面板 (外观模式 + 色板 + 自定义) -->
      <div class="qc-hdr-pop" v-click-outside="closeThemeMenu">
        <button class="qc-icon-btn" aria-label="主题设置" title="主题设置" :aria-expanded="openThemeMenu" @click="toggleThemeMenu">
          <AppIcon name="palette" :size="20" />
        </button>
        <div v-if="openThemeMenu" class="qc-header-popover qc-theme-panel" role="dialog" aria-label="主题面板">
          <div class="qc-theme-section-label">外观模式</div>
          <div class="qc-theme-modes">
            <button v-for="m in [{k:'light',n:'浅色'},{k:'dark',n:'深色'},{k:'system',n:'跟随'}]" :key="m.k"
              class="qc-theme-mode" :class="{ 'is-active': themeMode === m.k }" @click="pickThemeMode(m.k)">{{ m.n }}</button>
          </div>
          <div class="qc-theme-section-label">主题色</div>
          <div class="qc-theme-swatches">
            <button v-for="h in themeHues" :key="h" class="qc-theme-swatch" :class="{ 'is-active': themeHue === h }"
              :style="{ background: hueColor(h) }" :title="hueName(h)" :aria-label="hueName(h)" @click="pickThemeHue(h)">
              <span v-if="themeHue === h" class="qc-theme-swatch-check">✓</span>
            </button>
          </div>
          <el-slider class="qc-theme-slider" :model-value="themeHue" :min="0" :max="359" :step="1" size="small"
            @change="pickThemeHue" aria-label="自定义主题色相" />
          <div class="qc-theme-custom-label">自定义 {{ themeHue }}°</div>
          <div class="qc-theme-section-label">信息密度</div>
          <div class="qc-theme-modes">
            <button v-for="d in DENSITY_MODES" :key="d.k"
              class="qc-theme-mode" :class="{ 'is-active': density === d.k }" @click="pickDensity(d.k)">{{ d.n }}</button>
          </div>
        </div>
      </div>
      <!-- V6.7.1 (PRD F-6.7.1): 导航形态快速切换 (桌面) -->
      <div v-if="!isMobile" class="qc-navmode-switch" v-click-outside="closeNavModeMenu">
        <button class="qc-icon-btn" :aria-label="'切换导航形态: ' + navModeLabel" :title="'导航形态: ' + navModeLabel" :aria-expanded="openNavModeMenu" @click="toggleNavModeMenu">
          <AppIcon name="layers" :size="20" />
        </button>
        <div v-if="openNavModeMenu" class="qc-navmode-menu" role="menu">
          <div v-for="m in NAV_MODES" :key="m.value"
            class="qc-user-dropdown-item qc-navmode-item" :class="{ 'is-active': navMode === m.value }"
            role="menuitem" tabindex="0" @click="pickNavMode(m.value)"
            @keydown.enter.prevent="pickNavMode(m.value)" @keydown.space.prevent="pickNavMode(m.value)"
          >
            <div class="qc-navmode-item-main">
              <span>{{ m.label }}</span>
              <AppIcon v-if="navMode === m.value" name="check" :size="14" />
            </div>
          </div>
        </div>
      </div>
      <div class="qc-user-menu" v-click-outside="closeUserMenu">
        <button class="qc-user-avatar" :aria-label="'用户菜单 ' + (currentUser?.username || '')" aria-haspopup="menu" :aria-expanded="showUserMenu" @click="openUserMenu">
          {{ (currentUser?.username || 'A').charAt(0).toUpperCase() }}
        </button>
        <div v-if="showUserMenu" class="qc-user-dropdown" role="menu">
          <div class="qc-user-dropdown-header">
            <span class="qc-user-dropdown-name">{{ currentUser?.username }}</span>
            <span v-if="currentUser?.role === 'guest'" class="qc-user-dropdown-chip">访客</span>
          </div>
          <div
            v-if="currentUser?.role === 'admin'"
            class="qc-user-dropdown-item" role="menuitem" tabindex="0"
            @click="menuItem(state.resetSetupWizard)()" @keydown.enter.prevent="menuItem(state.resetSetupWizard)()"
          >
            <AppIcon name="settings" :size="16" /> 重新运行初始化向导
          </div>
          <div
            v-if="currentUser?.role !== 'guest'"
            class="qc-user-dropdown-item" role="menuitem" tabindex="0"
            @click="menuItem(() => { if (state.showChangePassword) state.showChangePassword.value = true })()"
            @keydown.enter.prevent="menuItem(() => { if (state.showChangePassword) state.showChangePassword.value = true })()"
          >
            <AppIcon name="lock" :size="16" /> 修改密码
          </div>
          <div class="qc-user-dropdown-divider"></div>
          <div class="qc-user-dropdown-item is-danger" role="menuitem" tabindex="0" @click="handleLogout" @keydown.enter.prevent="handleLogout">
            <AppIcon name="log-out" :size="16" /> 退出登录
          </div>
        </div>
      </div>
    </div>
  </header>
  </div>
</template>
