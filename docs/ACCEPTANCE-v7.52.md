# 验收 v7.52.0 · 前端架构护栏

- **状态**：执行记录（工序 6-7 实况）。基线 7.49.0；本版为规划标号 v7.52.0 的开发成果，**未 bump/发版/打 tag**。
- **日期**：2026-12-18
- **FR 范围**：FR-752-A01 / A02 / A03 / A04 / D01（1 条 P0：A01；A02 P0）

## 1 交付清单

| FR | 实现 | 测试/门禁 | 证据 |
|---|---|---|---|
| A01 模板↔setup 交叉校验 | `frontend/scripts/check-setup-exposure.js`（新建，组件自动发现）、接入 `scripts/local-ci-gate.sh` | 自动发现数与 bp 采集数动态同源（42），差集断言 | `run-752-frontend.log` |
| A02 分层边界断言 | `tests/test_architecture_boundary.py`（新建）、`tests/parity_golden/layer_exemptions.json`（7 行豁免逐条附因） | 7 用例 | `run-752-arch.log` |
| A03 首屏预算 WARN + 懒加载 | `tests/test_bundle_budget_v534.py`（WARN 线 1,395,000B + 新增组件静态 import 断言） | 预算/懒加载断言 | 同上 |
| A04 指纹增量登记 | `tests/test_behavior_parity_630.py`、`tests/parity_golden/component_allowlist.json`、`tests/parity_golden/frontend_components_630.json`（StatePanel 指纹校准） | 增量 allowlist 断言 | 同上 |
| D01 C1 域自动发现 | `scripts/five_dim_audit.py`（FRONTEND_DOMAINS 由硬编码 7 域改为自动发现 44 域 + 14 exclude）、`docs/DEV-HANDOVER.md` | 4 用例 + 五维审计 | `run-752-arch.log` |

## 2 先红后绿 + 负向"改坏即红"

| FR | 红 | 绿 | 负向注入 |
|---|---|---|---|
| A02/D01 | 5 failed/2 passed | 7 passed | A02 真注入 `from api.v1 import market` 到 research_worker.py → 1 failed（抓取行301）→ 逐字节恢复；D01 真抹掉 marketplace-panel.js 6 处字面量 → C1 pass(1.0)→warn(0.977)、overall 100→95 → 恢复 |
| A01/A03/A04 | 7 failed（含 fixture 路径 bugs） | 全绿 | A01 注入 missingVar fixture → FAIL；A03 新组件改静态 import → 红；A04 注入 FreshPanel/GhostPanel 未登记 → 红、登记 reason 后放行 |

## 3 主理人独立出口验证（2026-12-18，不接受实现方自证）

```
$ PYTHONPATH= ./.venv/Scripts/python.exe -m pytest \
    tests/test_architecture_boundary.py tests/test_behavior_parity_630.py \
    tests/test_bundle_budget_v534.py -q
36 passed in 37.92s

$ node frontend/scripts/check-setup-exposure.js
components=42 legacy=41 new=1 warnings=29 failed=0     # 首版 WARN 策略生效

$ node frontend/scripts/check-templates.js
checked=9 failed=0

# 五维审计（C1 域自动发现）
overall=100.0 PASS, C1=pass value=1.0, 44/44 自动发现域 + 14 项"待接入"登记
```

## 4 判据逐条落定

| FR | 判据 | 结果 |
|---|---|---|
| A01 | 差集非空退出码1 / 注入 missingVar 即红 / 接入 local-ci-gate / 自动发现数同源 / check-templates 保持 | 达成（首版 42 组件 WARN 不 FAIL，legacy=41 new=1，29 条 WARN 留痕） |
| A02 | 7 行豁免逐条附因 / 新增越界即红 / 豁免≤7 只降不升 / 负向必红 | 达成（组合根 main_new.py 豁免，不做六边形全量改造） |
| A03 | WARN 线 1,395,000B / 预算≤1,400,000 只降不升 / 新增组件静态 import 必红 | 达成 |
| A04 | 未登记默认红 / REGEN 分组 diff / 禁同提交改 allowlist+模板 / 负向必红 | 达成（WaitFeedback 走 allowlist 豁免，StatePanel 指纹经授权精确校准） |
| D01 | 100.0 PASS 且 C1 覆盖新域 / 移除字面量 C1 降 warn / byproduct 清理 | 达成（44/44 自动发现 + 14 待接入登记，阈值 0.6→1.0 收紧） |

## 5 两个并行基线偏差的裁定（如实记录）

1. **42 vs 41 组件基线偏差**：7.51 FR-751-U01 新增 `wait-feedback.js`（静态 import），组件数 41→42。裁定：WaitFeedback 作为 7.51 合法新增写入 `component_allowlist.json` 附 reason（存量豁免）；A01 自动发现数改为与 bp 实时采集数动态同源（42）不写死；A03"本轮新增"定义为 v7.52 新增。**留痕**：WaitFeedback 静态 import 占用首屏源码，距"余量<5KB 启动分包"触发线更近，下轮分包评估需重测实际余量。
2. **StatePanel 指纹漂移**：7.51 改 `state-panel.js`（waitKey prop + 插槽 + onWaitCancel）未同步 golden，A04 常规跑红。裁定：主理人**书面授权**精确更新 golden 中 StatePanel 一项（从源码重算，其他 40 项不动），留痕；不整份 REGEN（避免变 42 牵连 A01）。这是门禁自身的一次合法基线校准，不是放宽判据。

## 6 连带发现 / 遗留（如实记录）

1. **D01 verdict 语义**：审计脚本原有 verdict 定义是"无 FAIL 即 PASS"，故 D01 负向降级时 verdict 仍显示 PASS，但 C1=warn、overall 100→95——判据要求的"C1 从 pass 降 warn/fail"成立。未改 verdict 逻辑（超角色边界），记录在案。
2. **14 项 exclude 的说明**：其中 3 项 v3 聚合子路由（空路径静态扫描无法展开）、1 项 WebSocket 通道（非 HTTP 扫描），均逐条附因并在 C1 明细显式标"待接入(已登记排除)"，不参与分母但绝不静默恒绿。
3. **A01 首版 WARN 策略**：29 条 WARN 是历史组件的潜在标识符差集（含 v-for 别名/全局助手/props 展开等保守误报），首版按 O-Q2 只告警不阻塞；需在 7.53 或后续版本逐条 triage 后再评估转 FAIL，未虚报为已清零。
3b. **首屏余量只剩 480 B**（实测 1,399,520 / 1,400,000，已落 WARN 带）：7.51 WaitFeedback 静态 import 吃掉几乎全部余量。**已触发"余量<5KB 启动分包"的触发线**——下一轮分包评估需优先处理（第一刀 PENDING_SPLIT v7.18-T1 `shortterm-page.js`），本版按裁定不擅自分包。
3c. **前端依赖环境债**：`gate:dist-sync` 内部 `npm ci` 会裁掉 package.json 未声明的 `@vue/compiler-dom`，导致 check-templates.js 一度 MODULE_NOT_FOUND；已用 `npm install --no-save --no-package-lock @vue/compiler-dom@3.5.42` 恢复本地，未改 package.json/lock。建议后续把该依赖登记为 devDependency（登记为后续项，本版不动依赖）。
3d. **dist-sync EXIT=1 根因再确认**：frontend 成员定位为共享工作区里 7.51 的 dist/css 产物尚未提交（index.html 指向新 hash、旧 asset 删除、app.css M/??），门禁比对的是 HEAD；本 FR 未改运行时 js 与 dist，重建前后 git status 一致。主理人重跑 180s 超时（exit=124，npm ci 环境性能），确认是环境问题非产物不一致。
4. **gate:dist-sync 环境卡住**：本机 npm ci 在此环境不稳定（7.51 也遇 ENOTEMPTY），frontend 的 dist-sync 命令卡住未一次跑完。主理人用轻量检查确认产物一致（index.html 引用 index-DgpthKSu.js，实际文件存在且含 qc-wait-feedback；7.52 只改测试/脚本未改运行时 js，无需重建），无遗留问题。这是环境问题非代码问题。

## 7 出口结论

5 条 FR 全部达成，负向"改坏即红"实证通过，主理人独立复验 36 passed + 模板编译 failed=0 + 五维 100.0 PASS + dist 产物一致，**7.52 出口通过，可进入 7.53**。未做任何破坏性操作（未改密/未 bump/未发版/未打 tag/未部署/未重启/未补数）。
