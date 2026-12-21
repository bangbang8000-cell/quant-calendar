// quant-calendar: merrill clock module (v3.0)
// 美林时钟核心逻辑 - 从 index.html 解耦
(function() {
  const { ref, computed, watch, onUnmounted } = Vue;

  // v3.13: 运行时取 CSS 令牌 (ECharts 画布无法解析 var(), 令牌优先, 字面量兜底)
  const getCSSVar = (n) => (getComputedStyle(document.documentElement).getPropertyValue(n) || '').trim();

  // ─── 常量 ─────────────────────────────────
  const FULL_CYCLE_MONTHS = 72;

  const charLabels = {
    gdp: 'GDP增长',
    corporate: '企业盈利',
    inventory: '库存周期',
    employment: '就业市场',
    policy: '货币政策'
  };

  const assetNames = {
    stock: '股票',
    bond: '债券',
    commodity: '大宗商品',
    cash: '现金'
  };

  // V5.7.2 (UX-07): 美林阶段 emoji → Lucide 图标名映射 (服务端配置 icon 为 emoji 时前端映射)
  const STAGE_ICON_MAP = {
    '🌱': 'sprout', '🔥': 'flame', '🌾': 'wheat', '❄️': 'snowflake',
    '📈': 'trending-up', '📉': 'trending-down', '📊': 'bar-chart-3',
    '💹': 'line-chart', '🏭': 'factory', '💰': 'banknote', '🛢': 'fuel'
  };

  const stageTaglines = {
    recovery: '股票为王 · 现金贬值',
    overheat: '商品为王 · 债券贬值',
    stagflation: '现金为王 · 商品次之',
    recession: '债券为王 · 现金次之'
  };

  // ─── 导出 composable ──────────────────────
  window.useMerrillClock = function() {
    // ===== 状态 =====
    // v7.19 (FR-4): 初始态不再伪造「复苏期 + 硬编码宏观指标」。
    // 旧实现把 2025 年的估计值写进默认值，接口失败时页面仍显示一个看似权威的「复苏期」，
    // 这是「周期走乱」的直接来源之一。现在 stage 为空 = 未就绪，由 UI 显示「计算中」/错误态。
    const merrillData = ref({
      stage: '',
      stage_cn: '',
      stage_name: '',
      name: '',
      icon: 'clock',
      color: 'var(--state-success-solid)',
      description: '',
      timing: {},
      indicators: {}
    });

    const merrillStagesConfig = ref({});
    const showMerrillDetail = ref(false);
    const merrillDetailData = ref({});
    // v3.22-I4: 历史周期时间轴
    const merrillTimeline = ref({ cycles: [] });
    // V5.21: 评估轨迹 (最近 N 次评估快照) — 体现「随大模型评估动态更新」
    const merrillSnapshots = ref([]);
    const merrillSnapshotsTotal = ref(0);
    const timelineLoading = ref(false);
    const merrillClockConfig = ref({ autoRefresh: true, refreshInterval: 300 });
    const merrillClockLastUpdated = ref('');
    const merrillReevalResult = ref('');
    const merrillReevalLoading = ref(false);
    const merrillPrevStage = ref('');
    // 6.3.1 (T-6.3.1.3): 美林时钟取数失败标志 (fetchMerrillClock catch 置 true, 供四态面板承接)
    const merrillError = ref(false);
    // v7.19 (FR-4): 数据新鲜度 —— 接口失败但有上次成功数据时置 stale, 页面标注「数据未更新（截至 X）」,
    // 不允许静默回退到某个默认阶段。
    const merrillStale = ref(false);
    const merrillDataAsOf = ref('');
    let _merrillLoadedOnce = false;
    // 6.6 (T-6.6.19, PRD FR-6.6.4 / 决策 D8): 数据订正元信息。
    // 宏观指标抓取修复后阶段结论必然变化(衰退→复苏), 必须向用户说明「为什么变了」。
    // null = 无订正记录 → 前端不显示角标。
    const merrillCorrection = ref(null);

    async function fetchMerrillCorrection() {
      try {
        // v7.51 (FR-751-U01): 慢端点接入长等待反馈；有旧数据时带 stale 角标
        const WF = window.QuantWaitFeedback || {};
        const doFetch = (typeof WF.wrapFetch === 'function')
          ? WF.wrapFetch('/api/market/merrill-clock/correction', {}, 'merrill-clock/correction',
              { hasStale: !!merrillCorrection.value && _merrillLoadedOnce, staleAsOf: merrillDataAsOf.value })
          : fetch('/api/market/merrill-clock/correction');
        const res = await doFetch;
        const data = await res.json();
        merrillCorrection.value = (data && data.success && data.data) ? data.data : null;
      } catch (e) {
        merrillCorrection.value = null;  // 订正信息不可用不影响主流程
      }
    }

    let merrillRefreshTimer = null;
    const clockPrevPos = { x: 0, y: 0 };
    let _lastClockStage = '';

    // ===== Computed =====
    const stages = computed(() => {
      const cfg = merrillStagesConfig.value;
      // v7.19 (FR-4): 四象限按标准美林周期顺时针排列（2 列栅格 → 左上/右上/右下/左下）：
      // 复苏(TL) → 过热(TR) → 滞胀(BR) → 衰退(BL)。旧顺序 recession/recovery/overheat/stagflation
      // 顺时针读是「衰退→复苏→滞胀→过热」，与周期顺序不符 —— 用户感知的「走乱」主要来自这里。
      const order = ['recovery', 'overheat', 'stagflation', 'recession'];
      return order.map(key => {
        const s = cfg[key] || {};
        return {
          key, name: s.name || key, icon: STAGE_ICON_MAP[s.icon] || 'bar-chart-3',
          color: s.color || getCSSVar('--text-tertiary') || '#888',
          // V5.31: 服务端阶段色为 Material 浅色系, 直接作底 + 白字仅 1.73~2.23:1; 改用「阶段色 14% 与卡片底
          // 混合」的浅底纹 (color-mix 随明暗主题自适应, 暗色不再是刺眼亮块), 文字用「阶段色 48% + 前景色」压深/提亮
          bg: 'color-mix(in srgb, ' + (s.color || 'var(--text-tertiary)') + ' 14%, var(--bg-card))',
          textColor: 'color-mix(in srgb, ' + (s.color || 'var(--text-tertiary)') + ' 48%, var(--qc-foreground))',
          tagline: s.allocation ? (stageTaglines[key] || '') : ''
        };
      });
    });

    const indicatorList = computed(() => {
      const ind = merrillData.value.indicators || {};
      return [
        { key: 'pmi', label: 'PMI', value: ind.pmi?.toFixed(2), color: ind.pmi >= 50 ? (getCSSVar('--color-success') || '#43a047') : (getCSSVar('--color-danger') || '#E53935') },
        { key: 'gdp', label: 'GDP增速', value: ind.gdp_growth?.toFixed(2) + '%', color: getCSSVar('--color-success') || '#43a047' },
        { key: 'cpi', label: 'CPI同比', value: ind.cpi?.toFixed(2) + '%', color: ind.cpi > 1.2 ? (getCSSVar('--color-danger') || '#E53935') : (getCSSVar('--color-success') || '#43a047') },
        { key: 'm2', label: 'M2增速', value: ind.m2_growth?.toFixed(2) + '%', color: getCSSVar('--color-success') || '#43a047' }
      ];
    });

    // v3.0: 通用维度评分构建器
    const buildDimensionScoreList = (scores) => {
      scores = scores || {};
      const dims = [
        { key: 'growth', label: '增长' },
        { key: 'inflation', label: '通胀' },
        { key: 'liquidity', label: '流动性' },
        { key: 'employment', label: '就业' },
        { key: 'external', label: '外部' }
      ];
      const G = () => getCSSVar('--color-success') || '#43a047'; const R = () => getCSSVar('--color-danger') || '#E53935'; const W = () => getCSSVar('--color-warning') || '#FF9800'; const levelColors = { '宽松': G(), '中位': W(), '偏低': R(), '高增长': G(), '承压': R(), '不利': R() };
      return dims.map(d => {
        const dim = scores[d.key] || {};
        const z = dim.score || 0;
        const barWidth = Math.min(100, Math.max(5, (z + 2) * 25));
        // V6.10 (C): 硬编码色改语义令牌 (原 #66BB6A/#FFB74D/#EF5350 不随主题, 暗色下与卡片对比不足)
        const barColor = z >= 0.3 ? 'var(--bar-fill-ok)' : z >= -0.3 ? 'var(--bar-fill-warn)' : 'var(--bar-fill-bad)';
        const scoreColor = z >= 0 ? 'var(--state-success-text)' : 'var(--state-danger-text)';
        return {
          key: d.key, label: d.label,
          scoreStr: z.toFixed(2),
          level: dim.level || '—',
          barWidth, barColor, scoreColor,
          color: levelColors[dim.level] || 'var(--text-tertiary)'
        };
      });
    };

    const dimensionScoreList = computed(() => buildDimensionScoreList(merrillData.value.dimension_scores));
    const detailDimensionScoreList = computed(() => buildDimensionScoreList(merrillDetailData.value._dimensions));

    const confidenceColor = computed(() => {
      const lvl = merrillData.value.confidence?.level || '';
      // V6.10 (D): 硬编码色改语义令牌
      return lvl === '高' ? 'var(--state-success-text)' : lvl === '中' ? 'var(--state-warning-text)' : lvl === '低' ? 'var(--state-danger-text)' : 'var(--text-secondary)';
    });

    const timelineStages = computed(() => {
      const cfg = merrillStagesConfig.value;
      const order = { recovery: 0, overheat: 1, stagflation: 2, recession: 3 };
      const full = {};
      for (const [key, s] of Object.entries(cfg)) {
        full[key] = {
          name: s.name,
          icon: s.icon,
          color: s.color,
          lightColor: s.bg_color,
          duration: '~' + (s.historical_stats?.avg_duration_months || 18) + '个月',
          order: order[key] || 0,
          period: s.case_studies?.[0]?.split('：')[0] || '',
          avgMonths: s.historical_stats?.avg_duration_months || 18
        };
      }
      return full;
    });

    const clockPosition = computed(() => {
      const stage = merrillData.value.stage;
      const positions = {
        recovery: { x: 150, y: 150 },
        overheat: { x: 150, y: 50 },
        stagflation: { x: 50, y: 50 },
        recession: { x: 50, y: 150 }
      };
      const pos = positions[stage] || { x: 150, y: 150 };
      const dims = merrillData.value.dimension_scores || {};
      const g = dims.growth?.score || 0;
      const inf = dims.inflation?.score || 0;
      const offsetX = Math.max(-30, Math.min(30, g * 15));
      const offsetY = Math.max(-30, Math.min(30, -inf * 15));
      return {
        x: pos.x + offsetX,
        y: pos.y + offsetY,
        prevX: clockPrevPos.x,
        prevY: clockPrevPos.y
      };
    });

    const merrillProgressStyle = computed(() => {
      const pct = Math.min(100, merrillData.value.timing?.progress_percent || 0);
      const color = merrillData.value.color || 'var(--state-success-solid)';
      const bg = pct > 100
        ? 'linear-gradient(90deg, ' + color + ', var(--state-warning-solid))'
        : color;
      return { width: pct + '%', background: bg };
    });

    // ===== 辅助函数 =====
    // v7.19 (FR-4): 删除死代码 getStageAngle —— 与 clockPosition 对同一阶段差 90°–180°，
    // 且全仓无调用方（保留会造成「两套角度映射」的误解）。指针/象限统一以 clockPosition 为准。

    function getCycleProgress() {
      return merrillData.value?.timing?.progress_percent || 0;
    }

    function getCurrentStageMonths() {
      return merrillData.value?.timing?.duration_months || 0;
    }

    function getStageTotalMonths() {
      return merrillData.value?.timing?.avg_duration_months || 18;
    }

    function isStageCompleted(stage) {
      const tl = timelineStages.value;
      const currentOrder = tl[merrillData.value.stage]?.order || 0;
      const targetOrder = tl[stage]?.order || 0;
      return targetOrder < currentOrder;
    }

    function getCharLabel(key) { return charLabels[key] || key; }
    function getAssetName(key) { return assetNames[key] || key; }
    function getRankColor(rank) {
      // V6.10 (C): 排名色改语义/中性令牌, 不再用固定 Tailwind 字面量
      // V6.12 (需求轮3·item4): 深实底+白字 -> 浅底深字 (配套 .asset-rank color: --text-primary)
      const colors = ['var(--state-success-tint)', 'var(--state-warning-tint)', 'var(--state-info-tint)', 'var(--qc-muted)'];
      return colors[rank - 1] || colors[3];
    }

    // ===== API 函数 =====
    async function fetchMerrillStages() {
      try {
        const res = await fetch('/api/market/merrill-clock/stages');
        const data = await res.json();
        if (data.success && data.data) {
          merrillStagesConfig.value = data.data;
        }
      } catch (e) {
        console.warn('获取美林时钟阶段配置失败');
      }
    }

    // v3.22-I4 + V4.0.1: 加载历史周期时间轴(最近4轮)
    async function loadMerrillTimeline() {
      timelineLoading.value = true;
      try {
        // V5.21: 评估轨迹与时间轴同批加载 (两者共同表达"周期演进")
        fetchMerrillSnapshots();
        const res = await fetch('/api/market/merrill-clock/timeline');
        const data = await res.json();
        if (data.success && data.data) {
          // V4.0.1: API 返回最新在前, 展示改为历史(第1轮)在上 → 反转
          const cycles = Array.isArray(data.data.cycles) ? data.data.cycles.slice().reverse() : [];
          merrillTimeline.value = { cycles };
        }
      } catch (e) {
        console.warn('获取美林时钟时间轴失败');
      } finally {
        timelineLoading.value = false;
      }
    }

    // v3.22-I4: 点击时间轴阶段 → 复用阶段详情弹窗
    async function showTimelineStage(stage) {
      await showStageDetail(stage);
    }

    // V5.21: 拉取评估轨迹 (非关键路径, 失败静默不影响主视图)
    async function fetchMerrillSnapshots() {
      try {
        const res = await fetch('/api/market/merrill-clock/snapshots?limit=30');
        const data = await res.json();
        if (data && data.success && data.data) {
          merrillSnapshots.value = data.data.items || [];
          merrillSnapshotsTotal.value = data.data.total || 0;
        }
      } catch (e) {
        console.warn('获取美林时钟评估轨迹失败');
      }
    }

    async function fetchMerrillClock() {
      merrillError.value = false;
      try {
        const res = await fetch('/api/market/merrill-clock');
        if (!res.ok) throw new Error('HTTP ' + res.status);
        const data = await res.json();
        // v7.19 (FR-4): 响应必须带 stage，否则视为失败（旧实现 `data.stage || 'recovery'`
        // 会把后端故障伪装成「复苏期」，用户完全无法察觉数据是假的）。
        if (!data || !data.stage) throw new Error('响应缺少 stage 字段');
        const stage = data.stage;
        const preset = merrillStagesConfig.value[stage] || {};
        merrillData.value = {
          ...preset,
          ...data,
          stage_cn: data.stage_cn || preset.stage_cn || '',
          stage_name: data.stage_name || preset.name || '',
          name: data.name || preset.name || '复苏期'
        };
        merrillClockLastUpdated.value = new Date().toLocaleTimeString('zh-CN');
        _merrillLoadedOnce = true;
        merrillStale.value = !!(data.stale || data.stale_snapshot);
        merrillDataAsOf.value = data.as_of || data.data_time || data.indicators_as_of || '';

        // 阶段变更检测
        if (merrillPrevStage.value && merrillPrevStage.value !== stage) {
          const cfg = merrillStagesConfig.value;
          const oldName = cfg[merrillPrevStage.value]?.name || merrillPrevStage.value;
          const newName = cfg[stage]?.name || stage;
          ElementPlus.ElMessage({
            message: '美林时钟阶段切换：' + oldName + ' → ' + newName,
            type: 'warning',
            duration: 6000,
            showClose: true
          });
        }
        merrillPrevStage.value = stage;
        // 6.6 (T-6.6.19): 顺带拉取订正元信息（失败静默，不影响主数据）
        fetchMerrillCorrection();
      } catch (e) {
        console.error('获取美林时钟失败:', e);
        // v7.19 (FR-4): 有历史成功数据 → 保留并标 stale；一无所有 → 才进入错误态。
        // 绝不写入伪造指标（旧实现会填入 pmi/gdp/cpi/m2 假值，看起来像真实数据）。
        merrillStale.value = _merrillLoadedOnce;
        merrillError.value = !_merrillLoadedOnce;
      }
    }

    async function showStageDetail(stage) {
      showMerrillDetail.value = true;
      document.documentElement.style.overflow = 'hidden';
      document.body.style.overflow = 'hidden';
      merrillDetailData.value = merrillStagesConfig.value[stage] || merrillStagesConfig.value.recovery || {};

      const isActive = merrillData.value?.stage === stage;
      merrillDetailData.value._isCurrent = isActive;
      if (isActive && merrillData.value) {
        merrillDetailData.value._nextPrediction = merrillData.value.next_stage_prediction;
        merrillDetailData.value._confidence = merrillData.value.confidence;
        merrillDetailData.value._stage = merrillData.value.stage;
        merrillDetailData.value._dimensions = merrillData.value.dimension_scores;
      }

      // 后台异步请求API更新（就地合并，避免整对象替换引发弹窗内容闪动）
      try {
        const res = await fetch('/api/market/merrill-clock/stage/' + stage);
        const data = await res.json();
        if (data.success && data.data) {
          const apiData = { ...merrillStagesConfig.value[stage], ...data.data };
          if (apiData._is_current !== undefined) {
            apiData._isCurrent = apiData._is_current;
          }
          if (apiData._current_timing) {
            apiData._currentTiming = apiData._current_timing;
          }
          if (apiData._last_period) {
            apiData._lastPeriod = apiData._last_period;
          }
          if (merrillDetailData.value._nextPrediction)
            apiData._nextPrediction = merrillDetailData.value._nextPrediction;
          if (merrillDetailData.value._confidence)
            apiData._confidence = merrillDetailData.value._confidence;
          if (merrillDetailData.value._stage)
            apiData._stage = merrillDetailData.value._stage;
          if (merrillDetailData.value._dimensions)
            apiData._dimensions = merrillDetailData.value._dimensions;
          // v3.17 UI修复: 就地合并（保留响应式引用，Vue 增量渲染，消除内容切换闪动）
          Object.assign(merrillDetailData.value, apiData);
        }
      } catch (e) {
        console.warn('获取阶段详情失败:', e);
      }
    }

    function saveMerrillClockConfig() {
      localStorage.setItem('merrill_clock_config', JSON.stringify({
        autoRefresh: merrillClockConfig.value.autoRefresh,
        refreshInterval: merrillClockConfig.value.refreshInterval
      }));
      if (merrillClockConfig.value.autoRefresh) {
        clearInterval(merrillRefreshTimer);
        merrillRefreshTimer = setInterval(fetchMerrillClock, merrillClockConfig.value.refreshInterval * 1000);
      } else {
        clearInterval(merrillRefreshTimer);
      }
      ElementPlus.ElMessage.success('美林时钟配置已保存');
    }

    async function doMerrillReevaluate() {
      merrillReevalLoading.value = true;
      merrillReevalResult.value = '';
      try {
        const res = await fetch('/api/market/merrill-clock/reevaluate', { method: 'POST' });
        const data = await res.json();
        if (data.success) {
          merrillReevalResult.value = '重评估完成：' + (data.stage_name || data.stage);
          await fetchMerrillClock();
          ElementPlus.ElMessage.success('重评估完成');
        } else {
          merrillReevalResult.value = (data.message || '重评估失败');
          ElementPlus.ElMessage.error(data.message || '重评估失败');
        }
      } catch (e) {
        merrillReevalResult.value = '请求失败';
        ElementPlus.ElMessage.error('重评估请求失败');
      } finally {
        merrillReevalLoading.value = false;
      }
    }

    // ===== 定时器管理 =====
    function startAutoRefresh() {
      const savedConfig = localStorage.getItem('merrill_clock_config');
      if (savedConfig) {
        try {
          const cfg = JSON.parse(savedConfig);
          merrillClockConfig.value = { ...merrillClockConfig.value, ...cfg };
        } catch (e) { /* ignore */ }
      }
      if (merrillClockConfig.value.autoRefresh) {
        merrillRefreshTimer = setInterval(() => {
          console.log('[美林时钟] 定时刷新...');
          fetchMerrillClock();
        }, merrillClockConfig.value.refreshInterval * 1000);
      }
    }

    function stopAutoRefresh() {
      if (merrillRefreshTimer) clearInterval(merrillRefreshTimer);
    }

    onUnmounted(() => {
      stopAutoRefresh();
    });

    // ===== 返回所有暴露的属性和方法 =====
    return {
      // 状态
      merrillData,
      merrillStagesConfig,
      showMerrillDetail,
      merrillDetailData,
      // v3.22-I4: 历史周期时间轴
      merrillTimeline,
      merrillSnapshots,
      merrillSnapshotsTotal,
      fetchMerrillSnapshots,
      timelineLoading,
      merrillClockConfig,
      merrillClockLastUpdated,
      // 6.6 (T-6.6.19): 数据订正角标
      merrillCorrection,
      fetchMerrillCorrection,
      merrillReevalResult,
      merrillReevalLoading,
      // Computed
      stages,
      indicatorList,
      dimensionScoreList,
      detailDimensionScoreList,
      confidenceColor,
      timelineStages,
      clockPosition,
      merrillProgressStyle,
      // 常量
      FULL_CYCLE_MONTHS,
      // 辅助函数
      getCycleProgress,
      getCurrentStageMonths,
      getStageTotalMonths,
      isStageCompleted,
      getCharLabel,
      getAssetName,
      getRankColor,
      // API
      fetchMerrillStages,
      fetchMerrillClock,
      merrillError,
      merrillStale,
      merrillDataAsOf,
      loadMerrillTimeline,
      showTimelineStage,
      showStageDetail,
      saveMerrillClockConfig,
      doMerrillReevaluate,
      startAutoRefresh,
      stopAutoRefresh
    };
  };
})();