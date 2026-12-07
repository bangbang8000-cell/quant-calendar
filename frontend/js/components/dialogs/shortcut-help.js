// quant-calendar: ShortcutHelpDialog 组件 (v3.11 / FR-3.11.2)
// 快捷键帮助对话框 — 从 index.html 拆出独立组件。
// 状态经 inject('qcState') 共享（提供方：app-logic.js setup）。
(function () {
  const { inject } = Vue;

  window.__quantComponents = window.__quantComponents || {};

  window.__quantComponents.ShortcutHelpDialog = {
    name: 'qc-shortcut-help-dialog',
    template: `
        <el-dialog v-model="shortcutHelpVisible" title="⌨ 键盘快捷键" width="440px">
            <!-- v7.31 (B2): 弹窗内容体走 DialogShell 契约（统一内边距与尺寸档） -->
            <qc-dialog-shell size="sm">
                <div class="shortcut-list">
                    <div class="shortcut-row" v-for="s in shortcutHelpItems" :key="s.keys">
                        <span class="shortcut-keys"><kbd>{{ s.keys }}</kbd></span>
                        <span class="shortcut-desc">{{ s.desc }}</span>
                    </div>
                </div>
            </qc-dialog-shell>
        </el-dialog>
    `,
    setup() {
      const state = inject('qcState');
      if (!state) return {};
      return { ...state };
    },
  };
})();
