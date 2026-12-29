// quant-calendar: 历史记录行组件 (v3.16 / FR-3.16.7 16.9)
// ai-page 评估历史/问股历史三视图共 6 处重复行模板收敛到本组件。
// 用法：
//   <qc-history-record :item="record" type="history" :show-dims="true" time-format="time"></qc-history-record>
//   <qc-history-record :item="session" type="chat" time-format="datetime"></qc-history-record>
// type: 'history' | 'chat'；timeFormat: 'time' | 'datetime'；showDims: 是否显示维度数。
(function () {
  const { computed, inject, onMounted, onUnmounted, watch } = Vue;

  window.__quantComponents = window.__quantComponents || {};

  window.__quantComponents.HistoryRecord = {
    name: 'qc-history-record',
    props: {
      item: { type: Object, required: true },
      type: { type: String, default: 'history' },
      showDims: { type: Boolean, default: false },
      timeFormat: { type: String, default: 'time' },
    },
    template: `
      <div class="ai-history-item border-bottom-light" :data-ctx-code="item.stock_code" :data-ctx-name="item.stock_name" :data-ctx-context="type === 'history' ? 'history' : 'chat'" :class="{'selected': isSelected}">
        <div @click.stop="toggleSelect" class="history-checkbox">
          <div class="checkbox-inner" :class="{'checked': isSelected}">{{ isSelected ? '✓' : '' }}</div>
        </div>
        <div class="history-content" @click="view">
          <div class="history-header">
            <div class="stock-info">
              <span class="stock-code">{{ item.stock_code }}</span>
              <span class="stock-name">{{ item.stock_name }}</span>
              <template v-if="type === 'history'">
                <span @click.stop="toggleWatchlist(item.stock_code, item.stock_name)" tabindex="0" role="button"
                      :aria-label="watchState.label" :title="watchState.label" class="history-star"
                      @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)"><qc-icon name="star" :size="14" :class="watchState.isWatched ? 'is-watched' : ''" /></span>
                <span v-if="evaluatedCodes.has(item.stock_code)" title="已AI评估" class="history-flag"><qc-icon name="bot" :size="14" /></span>
                <span v-if="klineLoadedCodes.has(item.stock_code)" title="已加载K线" class="history-flag"><qc-icon name="trending-up" :size="14" /></span>
              </template>
            </div>
            <span v-if="type === 'history'" class="score-badge-small" :style="{background: levelBg(item.result.level), color: levelColor(item.result.level)}">
              <span class="score-num">{{ fmtNum(item.result.total_score) }}</span>
              <span class="score-level">{{ item.result.level }}</span>
            </span>
            <span v-else class="score-badge-small chat-badge">
              <span class="score-num">{{ item.msg_count }}</span>
              <span class="score-level">条消息</span>
            </span>
          </div>
          <div class="history-footer">
            <span class="history-time"><qc-icon name="clock" :size="14" /> {{ timeText }}</span>
            <span class="history-provider"><qc-icon :name="providerIcon" :size="14" /> {{ providerText }}</span>
            <span v-if="type === 'history' && showDims" class="history-dims"><qc-icon name="flask-conical" :size="14" /> {{ dimsText }}</span>
            <!-- v7.58 (FR-759-U11): 评估历史行内实时价 / 当日涨跌 / 信号 -->
            <span v-if="rtInfo" class="rt-row-quote">
              <span :class="rtInfo.up ? 'is-up' : 'is-down'">{{ rtInfo.priceText }}</span>
              <span :class="rtInfo.up ? 'is-up' : 'is-down'">{{ rtInfo.pctText }}</span>
              <span v-if="rtInfo.signal" class="rt-warn-tag">{{ rtInfo.signal }}</span>
            </span>
          </div>
        </div>
        <div class="history-actions">
          <el-button size="small" type="danger" text @click.stop="remove" aria-label="删除记录"><qc-icon name="trash-2" :size="14" /></el-button>
        </div>
      </div>
    `,
    setup(props) {
      const state = inject('qcState');
      if (!state) return {};

      const isSelected = computed(() =>
        // v3.16 (bugfix): selectedHistoryIds/selectedChatIds 为 ref，须取 .value
        props.type === 'history'
          ? state.selectedHistoryIds.value.includes(props.item.id)
          : state.selectedChatIds.value.includes(props.item.id));

      const watchState = computed(() => {
        // v3.16 (bugfix): watchlistCodes 为 computed ref，须取 .value（否则 .has 未定义→渲染 TypeError→行空白）
        const has = state.watchlistCodes.value.has(props.item.stock_code);
        return { icon: 'star', isWatched: has, label: has ? '取消收藏' : '加入收藏' };
      });

      const providerIcon = computed(() => (props.type === 'history' ? 'bot' : 'message-circle'));
      const providerText = computed(() =>
        props.type === 'history'
          ? (props.item.result?.provider || '')
          : (props.item.first_msg || ''));
      const dimsText = computed(() => `${props.item.result?.dimensions?.length || 9}维度分析`);

      const timeText = computed(() => {
        const raw = props.type === 'history' ? props.item.evaluate_time : (props.item.created_at || '');
        if (!raw) return '';
        if (props.timeFormat === 'datetime') {
          return props.type === 'history'
            ? `${raw.split('T')[0]} ${(raw.split('T')[1] || '').split('.')[0]}`
            : `${raw.split('T')[0]} ${raw.split('T')[1]?.substring(0, 5) || ''}`;
        }
        return props.type === 'history'
          ? ((raw.split('T')[1] || '').split('.')[0] || raw)
          : (raw.split('T')[1]?.substring(0, 5) || '');
      });

      function toggleSelect() {
        if (props.type === 'history') state.toggleSelectHistory(props.item.id);
        else state.toggleSelectChat(props.item.id);
      }
      function view() {
        if (props.type === 'history') state.viewAiResult(props.item);
        else state.viewChatSession(props.item);
      }
      async function remove() {
        // V5.7.2 (UX-17): 危险操作二次确认
        try {
          await ElementPlus.ElMessageBox.confirm(
            props.type === 'history' ? '确定删除这条评估记录吗？此操作不可恢复。' : '确定删除这段对话吗？此操作不可恢复。',
            '删除确认',
            { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
          );
        } catch (e) { return; }
        if (props.type === 'history') state.deleteSingleHistory(props.item.id);
        else state.deleteChatSession(props.item.id);
      }
      function toggleWatchlist(code, name) { state.toggleWatchlist(code, name); }

      // v7.58 (FR-759-U11): 评估历史行内实时价/信号 — 记录级订阅 (owner=history:<id>)
      const _rtStore = () => (window.__quantModules && window.__quantModules.realtimeQuotesStore) || null;
      const _rtOwner = () => 'history:' + (props.item.id != null ? props.item.id : props.item.stock_code);
      const rtInfo = computed(() => {
        if (props.type !== 'history' || !props.item.stock_code) return null;
        const st = _rtStore();
        const q = st ? st.quote(props.item.stock_code) : null;
        if (!q) return null;
        const pct = Number(q.change_pct);
        const okPct = !isNaN(pct);
        const price = Number(q.price);
        const sig = st.signal(props.item.stock_code);
        return {
          priceText: isNaN(price) ? '' : price.toFixed(2),
          pctText: okPct ? ((pct > 0 ? '+' : '') + pct.toFixed(2) + '%') : '',
          up: okPct && pct >= 0,
          signal: sig ? sig.text : '',
        };
      });
      function _rtSync() {
        const st = _rtStore(); if (!st) return;
        if (props.type === 'history' && props.item.stock_code) st.subscribe(_rtOwner(), [props.item.stock_code]);
        else st.unsubscribe(_rtOwner());
      }
      if (typeof onMounted === 'function') onMounted(_rtSync);
      watch(function () { return props.item && props.item.stock_code; }, _rtSync);
      if (typeof onUnmounted === 'function') onUnmounted(function () { const st = _rtStore(); if (st) st.unsubscribe(_rtOwner()); });

      return {
        isSelected, watchState, providerIcon, providerText, dimsText, timeText, rtInfo,
        toggleSelect, view, remove, toggleWatchlist,
        keyClick: state.keyClick,
        fmtNum: state.fmtNum,
        evaluatedCodes: state.evaluatedCodes,
        klineLoadedCodes: state.klineLoadedCodes,
        levelColor: state.levelColor,
        levelBg: state.levelBg,
      };
    },
  };
})();
