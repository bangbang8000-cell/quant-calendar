// quant-calendar: 自选/评估历史域 realtime 模块 — 实时行情 store (v7.58)
// 帧契约 v3: 全量帧 + seq/时间戳; 合并/降级保留 last-good/无限重连/存活看门狗/1 分钟涨速展示。
// 兼容旧导出 (realtimeQuotes / quoteWarningFor …); 新 API 挂 window.__quantModules.realtimeQuotesStore。
(function () {
  if (!window.__quantModules) window.__quantModules = {};
  window.__quantModules.watchlist = window.__quantModules.watchlist || {};
  window.__quantModules.watchlist.realtime = {
    create: function (ctx) {
      const { ref, computed, watch, watchlist } = ctx;
      const __coreRT = (window.__quantModules && window.__quantModules.core) || {};
      const _degCopy = () => (window.__quantModules && window.__quantModules.degradedCopy) || (typeof require === 'function' ? require('../degraded-copy.js') : {});
      const __coreLC = (window.__quantModules && window.__quantModules.realtimeLifecycleCore) || {};
      const REALTIME_WS_PATH = __coreRT.REALTIME_WS_PATH || '/api/market/ws/quotes';
      const REALTIME_DEGRADED_TEXT = __coreRT.REALTIME_DEGRADED_TEXT;
      const REALTIME_FALLBACK_TEXT = __coreRT.REALTIME_FALLBACK_TEXT;
      const quoteFmt = __coreRT.quoteFmt || {
        price: v => (v == null ? '--' : Number(v).toFixed(2)),
        pct: v => (v == null ? '--' : Number(v).toFixed(2) + '%'),
        num: v => (v == null ? '--' : Number(v).toFixed(2)),
        color: () => '',
      };
      const REALTIME_RETRY_BASE_MS = 5000;
      const REALTIME_RETRY_CAP_MS = 30000;
      const DEFAULT_PUSH_MS = 5000;
      const MAX_CODES_PER_CONN = 200;
      const APPLY_DEBOUNCE_MS = 100;
      const DELAY_LAG_MS = 60000;
      const _lcNextBackoff = __coreLC.nextBackoff || function (n, base, cap) {
        return Math.min((base || REALTIME_RETRY_BASE_MS) * Math.pow(2, Math.max(0, n - 1)), cap || REALTIME_RETRY_CAP_MS);
      };
      const _lcShouldReconnect = __coreLC.shouldReconnect || function () { return true; };
      const _dataStatusFn = __coreLC.dataStatusText || function () { return ''; };
      const _frameTimeoutFn = __coreLC.frameTimeoutMs || function (p, trading) {
        return trading === false ? 300000 : Math.max(3 * (p || 5000), 30000);
      };
      const _jitterFn = __coreLC.jitterDelay || function (b, r) { return Math.round(b * (1 + (r || 0) * 0.2)); };
      const _lcWatchdogExpired = __coreLC.watchdogExpired || function (s, t, limit) {
        return s > 0 && (t - s) >= (limit || 8000);
      };
      const REALTIME_WATCHDOG_MS = __coreLC.DEFAULT_WATCHDOG_MS || 8000;
      const _now = (typeof ctx.now === 'function') ? ctx.now : function () { return Date.now(); };
      const _setT = (typeof ctx.setTimeout === 'function') ? ctx.setTimeout : setTimeout;
      const _clearT = (typeof ctx.clearTimeout === 'function') ? ctx.clearTimeout : clearTimeout;
      const _rand = (typeof ctx.random === 'function') ? ctx.random : function () { return Math.random(); };

      const realtimeQuotes = ref({});
      const realtimeDegraded = ref(false);
      const realtimeDegradedReason = ref('');
      const realtimeStale = ref(false);
      const realtimeWsState = ref('idle');
      const realtimeWsError = ref(null);
      const realtimePushIntervalMs = ref(DEFAULT_PUSH_MS);
      const realtimeLastFrameAt = ref(0);
      const realtimeLastGoodAt = ref(0);

      let _degMeta = {};
      let _conns = [];
      let _owners = {};
      let _applyTimer = null;
      let _pushMs = DEFAULT_PUSH_MS;
      let _lastFrameAt = 0;
      let _lastGoodAt = 0;

      // ── 时间工具 (+08:00 固定, 与宿主时区无关) ──────────────────────
      function _cst(ms) {
        const d = new Date(Number(ms) + 8 * 3600 * 1000);
        return { day: d.getUTCDay(), hm: d.getUTCHours() * 60 + d.getUTCMinutes() };
      }
      function _isTradingTime(ms) {
        const p = _cst(ms);
        if (p.day === 0 || p.day === 6) return false;
        return (p.hm >= 570 && p.hm <= 690) || (p.hm >= 780 && p.hm <= 900);
      }
      function _fmtTime(ms) {
        if (!ms) return '';
        const d = new Date(Number(ms) + 8 * 3600 * 1000);
        const p2 = function (n) { return (n < 10 ? '0' : '') + n; };
        return p2(d.getUTCHours()) + ':' + p2(d.getUTCMinutes()) + ':' + p2(d.getUTCSeconds());
      }
      function _frameTimeout(ms) { return _frameTimeoutFn(_pushMs, _isTradingTime(ms)); }

      // ── 状态广播 (顶栏降级细条消费) ────────────────────────────────
      function _emitRealtime() {
        try {
          window.dispatchEvent(new CustomEvent('qc:realtime', {
            detail: {
              state: realtimeWsState.value,
              degraded: realtimeDegraded.value,
              reason: realtimeDegradedReason.value,
              stale: realtimeStale.value,
            },
          }));
        } catch (e) { /* 无 CustomEvent 环境静默 */ }
      }
      function _syncState() {
        let st = 'idle';
        if (_conns.length) {
          if (_conns.some(function (c) { return c.state === 'open'; })) st = 'open';
          else if (_conns.some(function (c) { return c.state === 'connecting'; })) st = 'connecting';
          else if (_conns.some(function (c) { return c.state === 'offline'; })) st = 'offline';
        }
        if (realtimeWsState.value !== st) realtimeWsState.value = st;
      }
      function _dispatchAuthExpired() {
        try { window.dispatchEvent(new CustomEvent('qc:auth-expired')); } catch (e) { /* 静默 */ }
      }
      function _token() {
        try { return localStorage.getItem('quant_token') || ''; } catch (e) { return ''; }
      }

      // ── 订阅 owner 管理 (并集去重 + 100ms 合并 + ≤200 分片) ────────
      function _unionCodes() {
        const out = [], seen = {};
        Object.keys(_owners).forEach(function (k) {
          (_owners[k] || []).forEach(function (c) {
            if (c && !seen[c]) { seen[c] = 1; out.push(c); }
          });
        });
        return out;
      }
      function subscribe(ownerId, codes) {
        _owners[ownerId] = Array.isArray(codes) ? codes.filter(function (c) { return typeof c === 'string' && c; }) : [];
        _scheduleApply();
      }
      function unsubscribe(ownerId) {
        if (!Object.prototype.hasOwnProperty.call(_owners, ownerId)) return;
        delete _owners[ownerId];
        _scheduleApply();
      }
      function _scheduleApply() {
        if (_applyTimer) { _clearT(_applyTimer); _applyTimer = null; }
        _applyTimer = _setT(function () { _applyTimer = null; _applySubscription(); }, APPLY_DEBOUNCE_MS);
      }
      function _pruneUnsubscribed(codes) {
        const cur = realtimeQuotes.value || {};
        const keep = {};
        codes.forEach(function (c) { keep[c] = 1; });
        const next = {};
        let changed = false;
        Object.keys(cur).forEach(function (c) {
          if (keep[c]) next[c] = cur[c]; else changed = true;
        });
        if (changed) realtimeQuotes.value = next;
      }
      function _newConn(codes) {
        return { ws: null, state: 'idle', codes: codes || [], retryCount: 0,
          retryTimer: null, watchdogTimer: null, livenessTimer: null, startedAt: 0, lastFrameAt: 0 };
      }
      function _sendSubscribe(conn) {
        if (!conn || !conn.ws || conn.ws.readyState !== 1) return;
        if (!conn.codes || !conn.codes.length) return;
        conn.ws.send(JSON.stringify({ subscribe: conn.codes }));
      }
      function _applySubscription() {
        const all = _unionCodes();
        const chunks = [];
        for (let i = 0; i < all.length; i += MAX_CODES_PER_CONN) chunks.push(all.slice(i, i + MAX_CODES_PER_CONN));
        while (_conns.length > chunks.length) _closeConn(_conns.pop());
        for (let i = 0; i < chunks.length; i++) {
          let c = _conns[i];
          if (!c) { c = _newConn(chunks[i]); _conns.push(c); }
          else {
            const changed = c.codes.join(',') !== chunks[i].join(',');
            c.codes = chunks[i];
            if (changed && c.state === 'open') _sendSubscribe(c);
          }
          if (c.state === 'idle' && _token()) connectOne(c);
        }
        _syncState();
        _pruneUnsubscribed(all);
        _emitRealtime();
      }
      function _closeConn(conn) {
        if (!conn) return;
        if (conn.retryTimer) { _clearT(conn.retryTimer); conn.retryTimer = null; }
        _clearLiveness(conn);
        _realtimeClearWatchdog(conn);
        const ws = conn.ws; conn.ws = null;
        if (ws) {
          try { ws.onopen = ws.onmessage = ws.onerror = ws.onclose = null; ws.close(); } catch (e) { /* 忽略 */ }
        }
        conn.state = 'idle';
      }

      // ── 看门狗 / 存活 / 退避 ──────────────────────────────────────
      function _realtimeClearWatchdog(conn) {
        if (conn && conn.watchdogTimer) { _clearT(conn.watchdogTimer); conn.watchdogTimer = null; }
      }
      function _realtimeArmWatchdog(conn) {
        _realtimeClearWatchdog(conn);
        conn.startedAt = _now();
        conn.watchdogTimer = _setT(function () {
          conn.watchdogTimer = null;
          if (conn.state !== 'open' && _lcWatchdogExpired(conn.startedAt, _now(), REALTIME_WATCHDOG_MS)) {
            conn.state = 'offline';
            _syncState(); _emitRealtime();
            const ws = conn.ws; conn.ws = null;
            if (ws) { try { ws.onopen = ws.onmessage = ws.onerror = ws.onclose = null; ws.close(); } catch (e) { /* 忽略 */ } }
            _realtimeScheduleRetry(conn);
          }
        }, REALTIME_WATCHDOG_MS);
      }
      function _realtimeScheduleRetry(conn) {
        if (conn.retryTimer) { _clearT(conn.retryTimer); conn.retryTimer = null; }
        if (!conn.codes || !conn.codes.length || !_token()) return;
        conn.retryCount = (conn.retryCount || 0) + 1;
        const base = _lcNextBackoff(conn.retryCount, REALTIME_RETRY_BASE_MS, REALTIME_RETRY_CAP_MS);
        const delay = _jitterFn(base, _rand());
        conn.retryTimer = _setT(function () {
          conn.retryTimer = null;
          if (conn.state !== 'open') connectOne(conn);
        }, delay);
      }
      function _clearLiveness(conn) {
        if (conn && conn.livenessTimer) { _clearT(conn.livenessTimer); conn.livenessTimer = null; }
      }
      function _armLiveness(conn) {
        _clearLiveness(conn);
        const wait = _frameTimeout(_now()) + 60;
        conn.livenessTimer = _setT(function () {
          conn.livenessTimer = null;
          if (conn.state !== 'open') return;
          const last = conn.lastFrameAt || conn.startedAt || 0;
          if ((_now() - last) >= _frameTimeout(_now())) _forceReconnect(conn);
          else _armLiveness(conn);
        }, wait);
      }
      function _forceReconnect(conn) {
        if (!conn) return;
        _realtimeClearWatchdog(conn);
        _clearLiveness(conn);
        if (conn.retryTimer) { _clearT(conn.retryTimer); conn.retryTimer = null; }
        const ws = conn.ws; conn.ws = null;
        if (ws) { try { ws.onopen = ws.onmessage = ws.onerror = ws.onclose = null; ws.close(); } catch (e) { /* 忽略 */ } }
        conn.retryCount = 0;
        conn.state = 'idle';
        _syncState(); _emitRealtime();
        if (conn.codes && conn.codes.length && _token()) connectOne(conn);
      }
      function _reconnectAll() {
        if (!_token()) return;
        if (!_conns.length) { _applySubscription(); return; }
        _conns.forEach(function (conn) {
          if (conn.state !== 'open') {
            if (conn.retryTimer) { _clearT(conn.retryTimer); conn.retryTimer = null; }
            conn.retryCount = 0;
            connectOne(conn);
          } else if (conn.lastFrameAt && (_now() - conn.lastFrameAt) > _frameTimeout(_now())) {
            _forceReconnect(conn);
          }
        });
      }

      // ── 帧处理 ────────────────────────────────────────────────────
      function _handleQuotes(msg, conn) {
        const now = _now();
        conn.lastFrameAt = now;
        _lastFrameAt = now; realtimeLastFrameAt.value = now;
        if (typeof msg.push_interval_ms === 'number' && msg.push_interval_ms > 0) {
          _pushMs = msg.push_interval_ms;
          realtimePushIntervalMs.value = _pushMs;
        }
        const degraded = !!msg.degraded;
        const stale = degraded || msg.stale === true;
        const serverTs = (typeof msg.server_ts === 'number') ? msg.server_ts : now;
        realtimeDegraded.value = degraded;
        realtimeStale.value = stale;
        if (degraded || stale) {
          const meta = _degCopy().fromMessage && _degCopy().fromMessage(msg);
          _degMeta = { source: (meta && meta.source) || '实时行情', as_of: _fmtTime(serverTs) };
          realtimeDegradedReason.value = msg.reason || (meta && meta.reason) || 'upstream_unreachable';
        } else {
          realtimeDegradedReason.value = '';
          _degMeta = {};
          realtimeWsError.value = null;
        }
        _emitRealtime();
        const list = Array.isArray(msg.data) ? msg.data : null;
        if (!list) return;
        const lag = (typeof msg.lag_ms === 'number') ? msg.lag_ms
          : ((typeof msg.quote_ts === 'number' && typeof msg.server_ts === 'number') ? msg.server_ts - msg.quote_ts : null);
        const isDelta = msg.delta === true;
        if (!isDelta && list.length === 0 && (degraded || stale)) return;   // 降级空帧不清空
        const base = isDelta ? Object.assign({}, realtimeQuotes.value) : {};
        let any = 0;
        for (let i = 0; i < list.length; i++) {
          const q = list[i];
          if (!q || !q.code) continue;
          const merged = Object.assign({}, isDelta ? (base[q.code] || {}) : {}, q);
          merged._at = now;
          merged._srv = serverTs;
          merged._lag = (typeof q.lag_ms === 'number') ? q.lag_ms : lag;
          merged._stale = stale;
          base[q.code] = merged;
          any++;
        }
        if (!isDelta && list.length === 0) return;        // 非降级的空全量帧也不清表
        realtimeQuotes.value = base;
        if (!degraded && !stale && any > 0) {
          _lastGoodAt = now; realtimeLastGoodAt.value = now;
        }
      }

      // ── 连接 ──────────────────────────────────────────────────────
      function connectOne(conn) {
        if (!conn || conn.state === 'open' || conn.state === 'connecting') return;
        if (!conn.codes || !conn.codes.length) return;
        const token = _token();
        if (!token || !__coreRT.buildRealtimeWsUrl) return;
        let url;
        try {
          url = __coreRT.buildRealtimeWsUrl() + '?token=' + encodeURIComponent(token);
        } catch (e) {
          conn.state = 'offline'; _syncState(); realtimeDegraded.value = true; _emitRealtime(); return;
        }
        conn.state = 'connecting';
        _syncState(); _emitRealtime();
        _realtimeArmWatchdog(conn);
        let ws = null;
        try {
          ws = new WebSocket(url);
        } catch (e) {
          conn.state = 'offline'; _syncState(); realtimeDegraded.value = true; _emitRealtime(); return;
        }
        conn.ws = ws;
        ws.onopen = function () {
          conn.state = 'open';
          conn.retryCount = 0;
          _realtimeClearWatchdog(conn);
          conn.lastFrameAt = _now();
          _lastFrameAt = conn.lastFrameAt; realtimeLastFrameAt.value = _lastFrameAt;
          _syncState(); _emitRealtime();
          _sendSubscribe(conn);
          _armLiveness(conn);
        };
        ws.onmessage = function (evt) {
          let msg = null;
          try { msg = JSON.parse(evt.data || '{}'); } catch (e) { return; }
          if (!msg) return;
          if (msg.type === 'ping') {
            conn.lastFrameAt = _now();
            _lastFrameAt = conn.lastFrameAt; realtimeLastFrameAt.value = _lastFrameAt;
            _armLiveness(conn);
            return;
          }
          if (msg.type === 'error') {
            realtimeWsError.value = { code: msg.code || 'error', message: msg.message || '订阅失败' };
            _emitRealtime();
            return;
          }
          if (msg.type !== 'quotes') return;
          _handleQuotes(msg, conn);
        };
        ws.onerror = function () {
          conn.state = 'offline'; _syncState(); _emitRealtime();
        };
        ws.onclose = function (ev) {
          _realtimeClearWatchdog(conn);
          _clearLiveness(conn);
          conn.ws = null;
          const code = ev && ev.code;
          if (code === 4401 || code === 4403) {
            conn.state = 'offline'; _syncState(); _emitRealtime();
            _dispatchAuthExpired();
            return;
          }
          if (code === 1000) { conn.state = 'idle'; _syncState(); return; }
          conn.state = 'offline'; _syncState(); _emitRealtime();
          _realtimeScheduleRetry(conn);
        };
      }
      function connectRealtimeQuotes() {
        if (!_token() || !__coreRT.buildRealtimeWsUrl) return;
        _applySubscription();
      }
      function disconnectRealtimeQuotes() {
        _conns.slice().forEach(_closeConn);
        _conns = [];
        if (_applyTimer) { _clearT(_applyTimer); _applyTimer = null; }
        realtimeQuotes.value = {};
        realtimeDegraded.value = false;
        realtimeDegradedReason.value = '';
        realtimeStale.value = false;
        realtimeWsError.value = null;
        realtimeWsState.value = 'idle';
        realtimeLastFrameAt.value = 0;
        realtimeLastGoodAt.value = 0;
        _degMeta = {}; _lastFrameAt = 0; _lastGoodAt = 0;
        _emitRealtime();
      }

      // ── 兼容读取 / 业务辅助 ───────────────────────────────────────
      function quoteOf(code) { return realtimeQuotes.value[code] || null; }
      function signalOf(code) {
        const q = quoteOf(code);
        if (!q) return null;
        if (typeof __coreRT.signalFor === 'function') return __coreRT.signalFor(q);
        const t = __coreRT.checkQuoteWarning ? __coreRT.checkQuoteWarning(q) : null;
        return t ? { type: 'legacy', text: t, severity: 'warning', value: null, threshold: null, ts: q.ts || null } : null;
      }
      function quoteWarningFor(code) {
        const s = signalOf(code);
        return s ? s.text : null;
      }
      function realtimeQuoteColor(code) { return quoteFmt.color(quoteOf(code)); }
      function realtimePriceText(code) { return quoteFmt.price(quoteOf(code) && quoteOf(code).price); }
      function realtimePctText(code) { return quoteFmt.pct(quoteOf(code) && quoteOf(code).change_pct); }
      function realtimeRatioText(code, field) { return quoteFmt.num(quoteOf(code) && quoteOf(code)[field]); }
      function realtimeRatioAvailable(code, field) {
        const q = quoteOf(code);
        if (!q) return false;
        return quoteFmt.num(q[field]) !== '--';
      }
      function realtimeQuoteChangePct(code) {
        const q = quoteOf(code);
        if (!q) return null;
        const n = Number(q.change_pct);
        return isNaN(n) ? null : n;
      }
      function realtimeQuoteDelayed(code) {
        const q = quoteOf(code);
        if (!q) return false;
        const now = _now();
        if (!_isTradingTime(now)) return false;
        if (realtimeStale.value || realtimeWsState.value !== 'open') return true;
        if (typeof q._lag === 'number' && q._lag > DELAY_LAG_MS) return true;
        return !!(q._at && (now - q._at) > _frameTimeout(now));
      }
      function realtimeQuoteClosed() { return !_isTradingTime(_now()); }
      function realtimeQuoteTitle(code) {
        const q = quoteOf(code);
        if (!q) return '';
        const qt = _fmtTime(q.ts || q._srv || q._at) || '--:--:--';
        const ut = _fmtTime(q._srv || q._at) || '--:--:--';
        let s = '报价 ' + qt + ' · 更新 ' + ut;
        if (realtimeQuoteDelayed(code)) s += ' · 延迟';
        else if (realtimeQuoteClosed()) s += ' · 已收盘快照';
        return s;
      }
      function realtimeSignalSummary() {
        const out = { volume: 0, rise: 0, fall: 0, text: '暂无预警' };
        Object.keys(realtimeQuotes.value || {}).forEach(function (code) {
          const s = signalOf(code);
          if (!s) return;
          if (s.type === 'volume_spike') out.volume++;
          else if (s.type === 'rise_speed') out.rise++;
          else if (s.type === 'fall_speed') out.fall++;
        });
        const parts = [];
        if (out.volume) parts.push('放量预警 ' + out.volume);
        if (out.rise) parts.push('涨速预警 ' + out.rise);
        if (out.fall) parts.push('跌速预警 ' + out.fall);
        if (parts.length) out.text = parts.join(' · ');
        return out;
      }
      function realtimeWsStateText() {
        const fn = __coreLC.stateText || function (s, o) {
          if (s === 'open') return '实时已连接';
          if (s === 'connecting') return '连接中…';
          if (s === 'offline') return (o && o.degraded) ? (REALTIME_FALLBACK_TEXT || '') : '连接已断开，正在重连…';
          return '未连接';
        };
        return fn(realtimeWsState.value, { degraded: realtimeDegraded.value, reason: realtimeDegradedReason.value });
      }
      function realtimeDataStatusText() {
        return _dataStatusFn({
          ws: realtimeWsState.value,
          hasData: Object.keys(realtimeQuotes.value || {}).length > 0,
          stale: realtimeStale.value,
          degraded: realtimeDegraded.value,
          closed: !_isTradingTime(_now()),
          snapshotAt: _fmtTime(_lastGoodAt || _lastFrameAt),
        });
      }
      function realtimeDegradedText() {
        const c = _degCopy();
        return c.textFor ? c.textFor(realtimeDegradedReason.value, REALTIME_DEGRADED_TEXT) : REALTIME_DEGRADED_TEXT;
      }
      function degradedNotice() {
        const c = _degCopy();
        return c.notice ? c.notice(realtimeDegradedReason.value, _degMeta, realtimeWsStateText()) : realtimeWsStateText();
      }
      function statusOf() {
        return {
          ws: realtimeWsState.value, stale: realtimeStale.value, degraded: realtimeDegraded.value,
          reason: realtimeDegradedReason.value, error: realtimeWsError.value,
          lastFrameAt: realtimeLastFrameAt.value, lastGoodAt: realtimeLastGoodAt.value,
          pushIntervalMs: realtimePushIntervalMs.value,
          subscribed: _unionCodes().length, owners: Object.keys(_owners),
        };
      }

      // ── 接线 ──────────────────────────────────────────────────────
      function _onAuthChanged() {
        if (_token()) {
          _conns.forEach(function (c) { c.retryCount = 0; });
          connectRealtimeQuotes();
        } else {
          disconnectRealtimeQuotes();
        }
      }
      function _onVisibility() {
        if (typeof document !== 'undefined' && document.visibilityState === 'visible') _reconnectAll();
      }
      if (typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
        window.addEventListener('qc:auth-changed', function () { _setT(_onAuthChanged, 0); });
        window.addEventListener('storage', function (e) {
          if (e && (e.key === 'quant_token' || e.key === null)) _onAuthChanged();
        });
        window.addEventListener('online', _reconnectAll);
        window.addEventListener('pageshow', _reconnectAll);
      }
      if (typeof document !== 'undefined' && typeof document.addEventListener === 'function') {
        document.addEventListener('visibilitychange', _onVisibility);
      }
      if (watchlist) {
        watch(watchlist, function () {
          subscribe('watchlist', (watchlist.value || []).map(function (s) { return s && s.code; }));
        });
        if (watchlist.value && watchlist.value.length) {
          subscribe('watchlist', watchlist.value.map(function (s) { return s && s.code; }));
        }
      }
      if (_token()) _setT(connectRealtimeQuotes, 500);

      const storeApi = {
        subscribe: subscribe, unsubscribe: unsubscribe,
        quote: quoteOf, signal: signalOf, status: statusOf,
      };
      try { window.__quantModules.realtimeQuotesStore = storeApi; } catch (e) { /* 忽略 */ }

      return {
        REALTIME_DEGRADED_TEXT, REALTIME_FALLBACK_TEXT, realtimeQuotes, realtimeDegraded, realtimeDegradedReason,
        realtimeStale, realtimeWsState, realtimeWsError, realtimePushIntervalMs, realtimeLastFrameAt,
        quoteWarningFor, realtimeQuoteSignal: signalOf, realtimeDegradedText, degradedNotice, realtimeQuoteColor,
        realtimePriceText, realtimePctText, realtimeRatioText, realtimeRatioAvailable, realtimeQuoteChangePct,
        realtimeQuoteDelayed, realtimeQuoteClosed, realtimeQuoteTitle, realtimeSignalSummary,
        realtimeDataStatusText, realtimeWsStateText, disconnectRealtimeQuotes, connectRealtimeQuotes,
        subscribe, unsubscribe, quote: quoteOf, signal: signalOf, status: statusOf,
      };
    },
  };
})();
