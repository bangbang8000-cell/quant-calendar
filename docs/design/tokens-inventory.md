# 设计令牌清单（v7.29 冻结）

> 来源：`frontend/css/tokens.css`（CSS 兜底）+ `frontend/js/themes.js`（运行期唯一权威）
> 生成方式：`python scripts/audit_ui.py --json reports/ui-audit/audit-latest.json`
> 本文件只登记家族与契约，逐条数值以源码为准，避免文档与实现漂移。

## 1. 令牌家族

| 家族 | 用途 | 说明 |
|---|---|---|
| `--qc-*` | 设计系统主命名空间 | 色阶 / 语义 / 角色 / 布局 / 密度 / 动效 |
| `--el-*` | Element Plus 变量桥 | 由 tokens.css 显式桥接到角色令牌，禁止逐组件打补丁 |
| `--surface-*` | 表面角色 | canvas / card / raised / sunken / input / hover |
| `--state-*` | 语义四态 | success / warning / danger / info × text / tint / solid / on-solid |
| `--market-*` | 涨跌 | fill（图形，≥3:1）/ text（文本，≥4.5:1），红涨绿跌固定 |
| `--font-*` | 兼容别名 | 指向 `--qc-font-size-*`，新代码禁用 |
| `--sp-*` / `--r-*` | 兼容别名 | 指向间距 / 圆角短名 |
| `--qc-role-*` | 排版角色（L3） | page-title / section-title / card-title / metric / body / table-head / caption / code |
| `--qc-card-*` / `--qc-row-height` / `--qc-section-gap` / `--qc-page-pad` | 密度令牌 | 由页面/根节点密度档提供，组件只读 |
| `--qc-elev-*` | 层级三通道 | resting / raised / overlay / inset |
| `--qc-motion-*` | 动效 | fast 120ms / base 200ms / slow 320ms + 标准缓动 |

## 2. 圆角单轨

| 短名 | 值 | 兼容别名 |
|---|---|---|
| `--qc-radius-sm` | 6px | `--qc-radius-small`、`--r-sm` |
| `--qc-radius-md` | 8px | `--qc-radius-medium`、`--r-md`、`--radius-2` |
| `--qc-radius-lg` | 12px | `--qc-radius-large`、`--r-lg`、`--card-radius` |
| `--qc-radius-xl` | 16px | `--r-xl` |
| `--qc-radius-full` | 9999px | `--r-full` |

## 3. 间距标尺

`--qc-space-1..12` = 4 / 8 / 12 / 16 / 20 / 24 / 32 / 40 / 48。
新代码禁止裸 px；存量按文件批次替换（预算见 `scripts/ci/ui-budget.json`）。

## 4. 密度三档

| 档位 | 触发 | `--qc-card-pad` | `--qc-card-gap` | `--qc-row-height` | `--qc-section-gap` | `--qc-page-pad` |
|---|---|---|---|---|---|---|
| 紧凑 | `html[data-density="compact"]` 或 `.qc-density-compact` | 12px | 8px | 34px | 16px | 12px |
| 标准 | 默认 / `.qc-density-standard` | 16px | 12px | 40px | 20px | 16px |
| 舒展 | `html[data-density="spacious"]` 或 `.qc-density-comfortable` | 20px | 16px | 48px | 24px | 24px |

## 5. 明暗对称契约

- 语义令牌（surface/text/border/state/market/nav/btn/chart）必须在明暗两侧同时定义；
- 运行期由 `applyTheme(mode, hue)` 覆盖，CSS 静态值仅作首屏兜底；
- 双源令牌数量只减不增（`tests/test_color_tokens.py`：上限 98）。

## 6. 校验

```bash
python scripts/audit_ui.py --check          # !important / 版本前缀类预算
python scripts/audit_ui.py --json out.json  # 令牌/类名/裸 px 全量
python -m pytest tests/test_color_tokens.py tests/test_theme_contrast.py \
  tests/test_surface_ladder.py tests/test_dark_residue.py -q
```
