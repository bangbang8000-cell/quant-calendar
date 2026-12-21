# 本地 Windows 已知失败（假红灯）清单 — FR-753-T05

> 生效版本：v7.53（2026-12-18）。原则：**本地固有环境失败不得计入产品回归结论**；
> 但不得靠"忽略失败"掩盖，必须带 `WIN-ENV:` 理由固定，并逐条写清成因。
> 唯一登记处：`tests/conftest.py::WIN_ENV_XFAILS` + 本清单；`pytest_collection_modifyitems` 是唯一施加点。

## 1 施加口径（CI 行为不变）

- 仅当 `platform.system() == "Windows"` **且** 非 `GITHUB_ACTIONS` 时施加
  `pytest.mark.xfail(reason="WIN-ENV: ...", strict=False)`。
- CI（ubuntu-latest，Linux）直接 `return`，**不施加任何 xfail**；这 3 条在 CI 仍按原始断言执行。
- `strict=False`：若本地环境恰好修好（如数据漂移被清理），显示 XPASS 而非失败，不会制造新红灯。

## 2 逐条成因

| # | 用例（nodeid） | 本地现象 | 真因 | 性质 | 处置 |
|---|---|---|---|---|---|
| 1 | `tests/test_p2_v712.py::test_seed_extract_strategy` | `ValueError: path is on mount 'C:', start on mount 'D:'` | pytest `tmp_path` 落在 `C:\Users\...\Temp`，而仓库在 `D:\`；`scripts/seed_marketplace.py::build_item` 调 `os.path.relpath(path, os.path.dirname(BASE))` 跨盘符抛错 | Windows 本地专有，CI(Linux) 单一根文件系统无此问题 | `WIN-ENV` xfail(strict=False)；不在业务代码里绕开 |
| 2 | `tests/test_p2_v712.py::test_seed_run_publishes_and_is_idempotent` | `assert len(report["seeded"]) == 1` 实际为 0 | 同一 `build_item` 跨盘符异常被 `seed.run` 捕获为 item 失败，导致 seeded 集合为空，属 #1 的下游表现 | 同上 | `WIN-ENV` xfail(strict=False) |
| 3 | `tests/test_terminology_unified.py::test_no_pinggu_leftover_in_active_sources` | 历史上断言残留「评股」失败 | `data/groups.json` 是运行期数据且被 `.gitignore` 忽略；本地长跑后漂移，CI 全新 checkout 无历史数据 | 本地数据漂移，非代码回归 | `WIN-ENV` xfail(strict=False)；**2026-12-18 复跑该条已 PASS**，当前显示 XPASS，不计红 |

> 注：`test_behavior_parity_630::test_frontend_component_fingerprints_unchanged` 曾是 7.31 的有意模板变更假红灯，
> 已用 `QC_PARITY_REGEN=1` 重建基准，当前不在 xfail 清单。

## 3 主理人痛点核查：16 分钟挂起与 16% 卡点

| 现象 | 实测核查（2026-12-18，本机 Windows） | 结论 |
|---|---|---|
| 本地全量 `pytest -m "not e2e and not network"` 16 分钟挂起（CI 同口径 8 分钟） | 2026-12-18 本轮实跑：`--maxfail=5` + 540s 硬超时，`REGRESSION_EXIT=124`，进度停在 **31%**，期间 0 F/0 E、仅 1 skip；未跑完。历史日志：`tmp_732_after.log` 683 passed/120.26s，`tmp_732_scope_baseline.log` 601 passed/285.21s（均非全量） | **不谎称全绿**：本地 Windows 全量速率约 31%/9min（预计 >25min），远慢于 CI 8min；**本地全量不可作为门禁依据**，出口以专项套件 + 负向注入证据为准 |
| 7.50 ops 成员跑到 16% 卡在 `test_cost_profile_732.py::test_tc_1_7_api_accepts_conservative_profile` | 单独实跑该条：`1 passed in 40.43s`，其中 `call 26.44s` + `setup 13.37s`，无挂起、无超时 | **不是失败项、也不是已知环境性红灯**：是合法慢路径（conservative 档回测）。在 5545 条全量中易被误判为"卡住"；建议后续给该类慢用例加独立 marker 与进度日志，但**不 xfail、不计入本 FR 的 3 条** |

## 4 验证方式

```bash
# 本地：应只出现 3 条 xfail（其中第 3 条可能 XPASS），无意外红
PYTHONPATH= ./.venv/Scripts/python.exe -m pytest \
  tests/test_p2_v712.py::test_seed_extract_strategy \
  tests/test_p2_v712.py::test_seed_run_publishes_and_is_idempotent \
  tests/test_terminology_unified.py::test_no_pinggu_leftover_in_active_sources -q

# CI：GITHUB_ACTIONS=1 时不施加 xfail（本轮无 CI 触发权限，只做静态核对）
```
