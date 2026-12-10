// quant-calendar: App 逻辑层 — 登录/登出/修改密码/初始化向导域 (FR-3.17.11.1 拆分自 app-logic.js)
// 经 window.__quantAppLogic.auth.create(ctx) 装配, 由 app-logic.js 解构注入 qcState
// ctx 依赖: currentUser/loadUserConfig/loadDates/loadDashboardData/loadHealthMetrics
//           loadConsensusData/applyTheme/maybeShowTour
(function () {
  window.__quantAppLogic = window.__quantAppLogic || {};
  window.__quantAppLogic.auth = {
    create: function (ctx) {
      const { currentUser, loadUserConfig, loadDates, loadDashboardData, loadDashboardCached, loadHealthMetrics,
              loadConsensusData, applyTheme, maybeShowTour, loadAiVendors,
              loadGroupConfig, groupsConfig } = ctx;

      // V6.11 (R2-11): 旧主题名应用必须保留已持久化色相 —— 走 themes.applyLegacyTheme,
      // 否则用户记录里的 'gold' 会把用户选的色相覆盖成默认 45 (实测刷新后主题色回退金色)。
      const _applyLegacyTheme = function (name) {
        const T = window.__quantModules && window.__quantModules.themes;
        return (T && T.applyLegacyTheme) ? T.applyLegacyTheme(name) : applyTheme(name);
      };

      // ===== 登录状态 =====
      // V5.20-fix: 记住上次登录的用户名 (仅用户名, 绝不存口令) — 修复「输入用户名无法保存」
      // 优先用 localStorage, 失败 (隐私模式/禁用存储) 时静默降级为空
      const LOGIN_USERNAME_KEY = 'qc_login_username';
      let _savedLoginUser = '';
      try { _savedLoginUser = localStorage.getItem(LOGIN_USERNAME_KEY) || ''; } catch (e) { _savedLoginUser = ''; }
      // v7.31.3: remember = 7 天免登录（默认勾选，本地/内网工具减少每日摩擦）。
      // 只延长令牌有效期，**不保存口令** —— 自动填充交给浏览器密码管理器（autocomplete）。
      const LOGIN_REMEMBER_KEY = 'qc_login_remember';
      let _savedRemember = true;
      try {
        const raw = localStorage.getItem(LOGIN_REMEMBER_KEY);
        if (raw !== null) _savedRemember = raw === '1';
      } catch (e) { /* 存储不可用则用默认 */ }
      const loginForm = ref({ username: _savedLoginUser, password: '', remember: _savedRemember });
      const TOKEN_EXPIRES_KEY = 'quant_token_expires_at';
      const logining = ref(false);
      const guestLogining = ref(false);  // v1.8.0: 访客登录

      // ===== v1.5.0: 修改密码 =====
      const showChangePassword = ref(false);
      const changePasswordForm = ref({ oldPassword: '', newPassword: '', confirmPassword: '' });
      const changingPassword = ref(false);

      // ===== v2.2: 初始化向导 =====
      const showSetupWizard = ref(false);
      const setupForm = ref({ newPassword: '', aiKey: '', aiProvider: 'deepseek', aiModel: 'deepseek-v4-flash', aiEndpoint: 'https://api.deepseek.com/v1', tushareToken: '' });
      const setupStep = ref(1);

      // ===== v2.2: 初始化向导 =====
      async function checkSetupWizard() {
        try {
          const res = await fetch('/api/setup/status');
          const data = await res.json();
          if (data.needed) {
            setupForm.value = { newPassword: '', aiKey: '', aiProvider: 'deepseek', aiModel: 'deepseek-v4-flash', aiEndpoint: 'https://api.deepseek.com/v1', tushareToken: '' };
            setupStep.value = 1;
            showSetupWizard.value = true;
          }
        } catch (e) { console.warn('[checkSetupWizard] failed:', e); }
      }

      async function completeSetupWizard() {
        try {
          const body = {
            new_password: setupForm.value.newPassword,
            ai_key: setupForm.value.aiKey,
            ai_provider: setupForm.value.aiProvider,
            ai_model: setupForm.value.aiModel,
            ai_endpoint: setupForm.value.aiEndpoint,
            tushare_token: setupForm.value.tushareToken
          };
          const res = await fetch('/api/setup/complete', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body)
          });
          const data = await res.json();
          if (data.success) {
            showSetupWizard.value = false;
            ElementPlus.ElMessage.success('初始化完成');
            await loadUserConfig();
          } else {
            ElementPlus.ElMessage.error(data.message || '保存失败');
          }
        } catch (e) {
          ElementPlus.ElMessage.error('保存失败');
        }
      }

      async function resetSetupWizard() {
        try {
          const res = await fetch('/api/setup/reset', { method: 'POST' });
          const data = await res.json();
          if (data.success) {
            showSetupWizard.value = true;
          }
        } catch (e) {
          ElementPlus.ElMessage.error('重置失败');
        }
      }

      // 6.6 (T-6.6.5, PRD FR-6.6.2): 认证态广播 —— 实时行情等订阅方据此连接/断开。
      // 单一事实源：任何登录路径（表单/访客/未来新增）只要调用本函数即可，
      // 订阅方无需逐处接线（现场 bug 正是「只在启动时连一次」造成的漏连）。
      function _notifyAuthChanged(loggedIn, username) {
        try {
          window.dispatchEvent(new CustomEvent('qc:auth-changed', {
            detail: { loggedIn: !!loggedIn, username: username || null },
          }));
        } catch (e) { /* 无 CustomEvent 环境静默降级 */ }
      }

      // ===== 登录登出 =====
      async function handleLogin() {
        if (!loginForm.value.username || !loginForm.value.password) {
          ElementPlus.ElMessage.warning('请输入用户名和密码');
          return;
        }
        logining.value = true;
        try {
          const res = await fetch('/api/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(loginForm.value)
          });
          const data = await res.json();
          if (data.success) {
            currentUser.value = data.user;
            localStorage.setItem('quant_user', JSON.stringify(data.user));
            localStorage.setItem('quant_token', data.data.access_token);
            // v7.31.3: 记下令牌到期时刻与「7 天免登录」偏好 —— 启动时先本地判过期，
            // 避免过期后先进主界面、被 401 踢出再 reload 的闪烁。
            try {
              if (data.data.expires_at) {
                localStorage.setItem(TOKEN_EXPIRES_KEY, String(data.data.expires_at));
              }
              localStorage.setItem(LOGIN_REMEMBER_KEY, loginForm.value.remember ? '1' : '0');
            } catch (e) { /* 存储不可用则仅会话生效 */ }
            // 6.6 (T-6.6.5): 登录成功后立即广播 —— 实时行情据此连接（此前整页不刷新则永不连接）
            _notifyAuthChanged(true, data.user && data.user.username);
            // V6.11 (R2-11): 用户记录的 theme 是旧主题名 (如 gold) —— 必须走 applyLegacyTheme,
            // 否则会把已持久化的色相覆盖成该主题的默认色相 (刷新后主题色回退金色)。
            _applyLegacyTheme(data.user.theme || 'gold');
            // V5.20-fix: 登录成功即记住用户名 — 下次打开登录页自动回填
            try { localStorage.setItem(LOGIN_USERNAME_KEY, loginForm.value.username || ''); } catch (e) { /* 存储不可用则忽略 */ }
            // V5.21-fix: 登录后必须重新加载组配置 — 否则 groupsConfig 为空, 一级菜单的组级隐藏失效
            // (此前只在应用启动的会话恢复路径加载, 表单登录不刷新页面时不会触发)
            if (typeof loadGroupConfig === 'function') await loadGroupConfig().catch(function () {});
            // V4.6 修复: 登录成功立即加载 AI 厂商(提前发出, 避免与系统配置页请求排队导致延迟)
            if (typeof loadAiVendors === 'function') loadAiVendors();
            await loadUserConfig();
            await loadDates();
            // V4.5 (FR-4.5.2): 并行加载(即时反馈) + loadDashboardCached(缓存防重复)
            await Promise.all([
              loadDashboardCached(),
              loadConsensusData(),
              loadHealthMetrics().catch(() => {}),
            ]);
            // v7.34 (R1 / PAG-01/SHL-03): 登录成功改为右上角轻提示, 不再压住页面标题
            (window.__quantModules && window.__quantModules.core ? window.__quantModules.core.showToast('登录成功', 'success') : ElementPlus.ElMessage.success('登录成功'));
            // V4.1 (FR-4.1.9): 默认口令登录 → 强制改密提示 (v7.34: 改为右上角轻提示, 不遮挡导航)
            if (data.data && data.data.must_change_password) {
              (window.__quantModules && window.__quantModules.core ? window.__quantModules.core.showToast('检测到默认口令，请立即在「系统」页修改管理员密码', 'warning', 5000) : ElementPlus.ElMessage.warning('检测到默认口令，请立即在「系统」页修改管理员密码'));
            }
            // v3.2.0-T22: 首次使用引导 (所有角色首次登录显示)
            maybeShowTour();
            // v2.2: 检查是否需要初始化向导
            if (data.user.role === 'admin') {
              setTimeout(checkSetupWizard, 500);
            }
          } else {
            ElementPlus.ElMessage.error(data.message || '登录失败');
          }
        } catch (e) {
          ElementPlus.ElMessage.error('登录失败');
        } finally {
          logining.value = false;
        }
      }

      // v1.8.0: 访客登录
      async function handleGuestLogin() {
        guestLogining.value = true;
        try {
          const res = await fetch('/api/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: 'guest', password: 'guest' })
          });
          const data = await res.json();
          if (data.success) {
            currentUser.value = data.user;
            localStorage.setItem('quant_user', JSON.stringify(data.user));
            localStorage.setItem('quant_token', data.data.access_token);
            // v7.31.3: 访客不享「7 天免登录」（保持 24h），但仍记到期时刻供启动判过期
            try {
              if (data.data.expires_at) {
                localStorage.setItem(TOKEN_EXPIRES_KEY, String(data.data.expires_at));
              }
            } catch (e) { /* 存储不可用则仅会话生效 */ }
            // 6.6 (T-6.6.5): 访客登录同样广播（与 handleLogin 一致）
            _notifyAuthChanged(true, data.user && data.user.username);
            _applyLegacyTheme(data.user.theme || 'gold');
            // V5.21-fix: 访客登录后同样重载组配置 (与 handleLogin 一致)
            if (typeof loadGroupConfig === 'function') await loadGroupConfig().catch(function () {});
            await loadUserConfig();
            await loadDates();
            await loadDashboardData();
            // v3.11 (FR-3.11.7): 访客登录后同样刷新数据源健康卡
            loadHealthMetrics().catch(() => {});
            await loadConsensusData();
            (window.__quantModules && window.__quantModules.core ? window.__quantModules.core.showToast('访客登录成功', 'success') : ElementPlus.ElMessage.success('访客登录成功'));
          } else {
            ElementPlus.ElMessage.error(data.message || '登录失败');
          }
        } catch (e) {
          ElementPlus.ElMessage.error('登录失败');
        } finally {
          guestLogining.value = false;
        }
      }

      function handleLogout() {
        ElementPlus.ElMessageBox.confirm('确定要退出登录吗？', '确认退出', {
          confirmButtonText: '退出',
          cancelButtonText: '取消',
          type: 'warning'
        }).then(() => {
          currentUser.value = null;
          // V4.2 (FR-4.2.7): 登出双清凭证 + 断开 WS
          localStorage.removeItem('quant_user');
          localStorage.removeItem('quant_token');
          // v7.31.3: 到期时刻一并清除（保留用户名与「7 天免登录」偏好，下次登录仍可用）
          try { localStorage.removeItem(TOKEN_EXPIRES_KEY); } catch (e) {}
          // 6.6 (T-6.6.5): 登出广播 —— 订阅方统一断开并清空报价/状态
          _notifyAuthChanged(false, null);
          // V5.21-fix: 清空组配置 — 避免下一个登录用户沿用上一个用户的菜单可见性
          try { if (groupsConfig) groupsConfig.value = {}; } catch (e) {}
          try {
            if (window.__quantWs && window.__quantWs.close) window.__quantWs.close();
          } catch (e) {}
          // V6.3.6 (安全): 清理 SW 按身份分区的 API 缓存 — 避免登出后业务数据/凭据响应残留在磁盘
          // (Cache API 对页面同样可见; 失败不影响登出本身)
          try {
            const cacheStore = window.caches;
            if (cacheStore && cacheStore.keys) {
              cacheStore.keys().then(keys => Promise.all(
                keys.filter(k => k.indexOf('quant-calendar-api-') === 0)
                  .map(k => cacheStore.delete(k))
              )).catch(() => {});
            }
          } catch (e) {}
        }).catch(() => {});
      }

      // ===== v1.5.0: 修改密码 =====
      async function doChangePassword() {
        if (!changePasswordForm.value.oldPassword) {
          ElementPlus.ElMessage.warning('请输入当前密码');
          return;
        }
        if (!changePasswordForm.value.newPassword || changePasswordForm.value.newPassword.length < 6) {
          ElementPlus.ElMessage.warning('新密码至少6位');
          return;
        }
        if (changePasswordForm.value.newPassword !== changePasswordForm.value.confirmPassword) {
          ElementPlus.ElMessage.warning('两次输入的新密码不一致');
          return;
        }
        changingPassword.value = true;
        try {
          const res = await fetch('/api/auth/change-password', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              old_password: changePasswordForm.value.oldPassword,
              new_password: changePasswordForm.value.newPassword
            })
          });
          const data = await res.json();
          if (res.ok) {
            ElementPlus.ElMessage.success('密码修改成功，请重新登录');
            showChangePassword.value = false;
            changePasswordForm.value = { oldPassword: '', newPassword: '', confirmPassword: '' };
            handleLogout();
          } else {
            ElementPlus.ElMessage.error(data.detail || '修改失败');
          }
        } catch (e) {
          ElementPlus.ElMessage.error('修改失败，请检查网络连接');
        } finally {
          changingPassword.value = false;
        }
      }

      return {
        loginForm, logining, guestLogining,
        showChangePassword, changePasswordForm, changingPassword,
        showSetupWizard, setupForm, setupStep,
        checkSetupWizard, completeSetupWizard, resetSetupWizard,
        handleLogin, handleGuestLogin, handleLogout, doChangePassword,
      };
    },
  };
})();
