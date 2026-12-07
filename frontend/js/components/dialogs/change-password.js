// quant-calendar: ChangePasswordDialog 组件 (v3.11 / FR-3.11.2)
// 修改密码对话框 — 从 index.html 拆出独立组件。
// 状态经 inject('qcState') 共享（提供方：app-logic.js setup）。
(function () {
  const { inject } = Vue;

  window.__quantComponents = window.__quantComponents || {};

  window.__quantComponents.ChangePasswordDialog = {
    name: 'qc-change-password-dialog',
    template: `
        <el-dialog v-model="showChangePassword" title="修改密码" width="440px" :close-on-click-modal="false">
            <!-- v7.31 (B2): 内容体走 DialogShell 契约，尺寸档与其余弹窗一致 -->
            <qc-dialog-shell size="sm">
                <el-form :model="changePasswordForm" label-width="80px">
                    <el-form-item label="当前密码">
                        <el-input v-model="changePasswordForm.oldPassword" type="password" placeholder="请输入当前密码" show-password />
                    </el-form-item>
                    <el-form-item label="新密码">
                        <el-input v-model="changePasswordForm.newPassword" type="password" placeholder="至少6位" show-password />
                    </el-form-item>
                    <el-form-item label="确认密码">
                        <el-input v-model="changePasswordForm.confirmPassword" type="password" placeholder="再次输入新密码" show-password @keyup.enter="doChangePassword" />
                    </el-form-item>
                </el-form>
            </qc-dialog-shell>
            <template #footer>
                <el-button @click="showChangePassword = false">取消</el-button>
                <el-button type="primary" @click="doChangePassword" :loading="changingPassword">确认修改</el-button>
            </template>
        </el-dialog>
    `,
    setup() {
      const state = inject('qcState');
      if (!state) return {};
      return { ...state };
    },
  };
})();
