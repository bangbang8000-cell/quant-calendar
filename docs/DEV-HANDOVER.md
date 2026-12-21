# 开发交接手册（DEV-HANDOVER）

> 面向「接手继续开发新功能」的实操手册。读完本文你应当能：独立起环境、看懂代码分层、按既有契约新增一个功能域、跑通全部门禁、避开已知的致命坑。
>
> - 版本：以 `backend/main_new.py::APP_VERSION` 为准（单一来源，不在文档写死版本号）
> - 仓库：`/home/evergreen/quant-calendar/quant-calendar-dev`（开发） / `quant-calendar-ops`（运行）
> - 本文与 `docs/HANDOVER.md`（历史变更流水）分工：**本文讲"怎么做"，HANDOVER 讲"做过什么"**
> - 最后更新：2026-11-20

---

## 0. 读完先做三件事

```bash
cd /home/evergreen/quant-calendar/quant-calendar-dev

# ① 静态层 10 秒自检（lint + 版本 + 前端模板编译）
bash scripts/local-ci-gate.sh --fast
# 期望末行: GATE_VERDICT=PASS (fast)

# ② 起一份临时实例, 验证"当前代码真能提供当前版本的功能", 验完自动关停
bash scripts/deploy-smoke.sh --port 8020
# 期望末行: SMOKE_VERDICT=PASS

# ③ 动代码前跑一次全量单测, 建立"改动前是绿的"这个基准
bash scripts/local-ci-gate.sh          # 约 3~4 分钟, 4459 用例
```

三件事都绿了再动手。**如果 ③ 一开始就是红的，先修基准，不要带着红基线开发** —— 否则你无法区分"我弄坏的"和"本来就坏的"。

---

## 1. 五分钟环境速查

### 1.1 关键路径

| 用途 | 路径 |
|---|---|
| 开发仓库 | `/home/evergreen/quant-calendar/quant-calendar-dev` |
| 运行仓库（生产配置） | `/home/evergreen/quant-calendar/quant-calendar-ops` |
| **测试用 Python**（唯一可用 venv） | `/home/evergreen/quant-calendar/quant-calendar-ops/.venv/bin/python` |
| 后端入口 / 版本单一来源 | `backend/main_new.py` |
| 前端构建配置 | `frontend/vite.config.mjs` |
| 构建产物（已入库） | `frontend/dist/` |
| SQLite 库 | `data/app.db` |
| 迁移清单 | `backend/migrations/` |

> **注意**：dev 目录下没有可用 venv，所有 pytest / 脚本一律用 ops 的 venv。`scripts/local-ci-gate.sh` 已自动探测，手动跑时请显式写全路径。

### 1.2 端口约定

| 端口 | 身份 | 配置 |
|---|---|---|
| 8001 | dev | `DEBUG=True` |
| 8000 | ops | `DEBUG=False` |
| 8020 | 冒烟临时实例 | 由 `deploy-smoke.sh` 起停 |

启动命令：

```bash
# dev
cd /home/evergreen/quant-calendar/quant-calendar-dev
PORT=8001 <ops venv>/bin/python -m backend.main_new

# ops
cd /home/evergreen/quant-calendar/quant-calendar-ops
PORT=8000 .venv/bin/python -m backend.main_new
```

`main_new.py` 在 `__main__` 分支会先跑 `startup_guard.preflight()`（端口占用 / 依赖缺失 / 目录不可写 / 库损坏），体检不过直接退出并写 `data/startup_check.json`，不抛裸栈。所以"起不来"先看这个文件。

### 1.3 依赖栈实测版本

```
Windows 开发机  Python 3.13.3 / Node v22.23.4
ubuntu 部署机   Python 3.14.4（系统 python，无 venv，PEP 668 保护）
fastapi 0.165.2    pydantic 2.14.4    uvicorn 0.56.0     ta-lib 0.8.4
pandas 3.1.2       numpy 2.5.5        duckdb 2.0.1       pytest 9.1.1
```

锁文件按 `uv pip compile --universal --python-version 3.11` 生成，**两侧 Python 大版本不同（3.13 / 3.14）但依赖版本逐个对齐**，所以判断环境是否可信看的是「逐包版本是否等于 lock」，不是 python 版本号。改依赖必须走 `uv pip compile` 重生成锁，**不要手写 lock 里的包名**：`TA-Lib` 与 uv 归一化的 `ta-lib` 大小写不一致会直接让「锁漂移」门禁变红（v7.40 踩过）。Python 3.14 上 `ta-lib` 有 cp314 manylinux wheel；PyPI 直连可能被 reset，用 `-i https://pypi.tuna.tsinghua.edu.cn/simple` 兜底。

---

## 2. 代码地图

### 2.1 后端（FastAPI，`backend/` 384 个 py）

分层原则：**领域模块（`backend/*.py`）不依赖 API 层，API 层只做参数校验与编排。**

```
backend/
├── main_new.py          入口 + APP_VERSION 单一来源 + 中间件 + /api/health
├── config.py            settings（读 .env）
├── db.py                SQLite 连接（WAL）
├── auth.py              get_current_user / get_active_user / get_admin_user / get_non_guest_user
├── rbac.py              角色权限矩阵
├── api/v1/
│   ├── router.py        路由汇总（57 个 include_router）—— 新路由必须在此登记
│   ├── market.py        行情（673 行，接近 700 上限）
│   ├── timing_api.py    择时（v7.5）
│   ├── pattern.py       形态匹配（v7.6）
│   ├── param_governance.py  参数治理（v7.7）
│   ├── execution.py     执行计划（v7.8）
│   ├── stock_report.py  五维报告（v7.9）
│   └── marketplace.py   策略市场（v7.10）
├── migrations/
│   ├── runner.py        ★ 迁移引擎 + _load_migrations() 显式 import 清单
│   └── _00NN_xxx.py     单条迁移（当前到 _0011）
├── timing/              v7.5 择时策略实现（8 策略 + Overlay + HMM）
├── pattern_match/       v7.6 四维特征 + DTW 匹配 + 案例库
├── shortterm/           短线复盘（三池/天梯/龙虎榜/情绪）
├── patterns/            v7.40 形态引擎（catalog 单一事实源 / engine / context 三级过滤 / service 缓存）
├── frames/              v7.40 信号框架（13 个算子 + service；道氏/波动带/九转/Ichimoku/缺口/MTF/缠论/谐波/SMC/波浪/威科夫/筹码/VSA）
├── strength/            v7.42 RS 相对强度（rs.py）与自研趋势拐点（turn.py）
├── screen/              v7.43 选股向形态（vcp.py 波动收缩）
├── periods.py           日线→周/月/季/年聚合（形态与框架共用，形态服务与框架服务都从这里取）
├── data_sources/        四源管理（sxsc-tushare → tushare → akshare → fuyao）
├── dwh/                 DuckDB 面板（唯一允许 import vendor 的地方）
└── strategy_sdk/        策略编写 SDK 与模板
```

### 2.2 前端（Vue 3 SPA，零构建原生 JS + Vite 打包）

**这是最容易踩坑的部分。** 前端不是标准 SFC 项目，而是"全局对象 + 字符串模板 + 运行时编译"。

```
frontend/
├── index.html           模板占位符 {{NONCE}} / {{APP_VERSION}} 由后端注入
├── src/
│   ├── globals.js       挂 window.Vue / window.ElementPlus
│   └── main.js          ★ 副作用 import 清单，顺序有约束
├── js/
│   ├── core.js          ★ apiFetch / withAuthHeaders（鉴权注入唯一实现）
│   ├── nav-merge-core.js ★ 导航结构单一来源（NEW_NAV，可被 node require 单测）
│   ├── command-panel-core.js  DEFAULT_COMMANDS / 快捷键
│   ├── locales/         五语包（zh-CN / zh-TW / en / ja / ko，key 必须一一对应）
│   ├── app-logic/       workspace.js（subPageNames）/ runtime.js（组件补注册）
│   └── components/
│       ├── strategies/view-part1.js + view-part2.js + view.js   页面模板分治
│       ├── research/view-part1.js  + view-part2.js + view.js
│       ├── overlay-radar.js          独立功能组件（qc-timing-radar）
│       └── ...
├── css/
│   ├── tokens.css       设计令牌（颜色/字号/间距，明暗两套）
│   └── themes-pages.css 页面级样式（新样式优先加这里）
└── dist/                构建产物（入库，改源码后必须重建）
```

### 2.3 前端组件生命周期（必须理解）

```
main.js 按顺序副作用 import
  ↓
组件文件执行 → window.__quantComponents.Xxx = { name: 'qc-xxx', template, setup }
  ↓
页面模板里写 <qc-xxx> 标签（字符串模板）
  ↓
runtime.js 在 mount / 切页时遍历 __quantComponents 补注册到 Vue app
  ↓
Vue 运行时编译字符串模板（★ 编译错误在浏览器控制台，构建期查不出来）
```

因为**组件注册对象创建时即取 `template` 的值**，页面模板片段（`view-part1/2.js`）必须先于组件文件加载。`main.js` 的 import 顺序是这个系统的隐藏契约。

---

## 3. 新增一个功能域：逐层落地清单

以下 12 步是一个功能域从后端到前端的完整链路。**少任何一步都会被门禁拦住**（后文第 4 节给了对应关系）。以 v7.11 的「择时雷达」为真实范例。

### 第 1 步：后端领域模块

```
backend/<domain>/            例: backend/timing/
├── __init__.py
├── strategies.py            策略实现
└── engine.py                计算引擎
```

约束：单个 `.py` **≤ 700 行**（`tests/test_module_size_630.py` 硬门禁）。超了就按职责拆。

### 第 2 步：数据库迁移（需要新表时）

新建 `backend/migrations/_00NN_<name>.py`，四要素缺一不可：

```python
VERSION = 12                    # 递增整数，不能跳号
NAME = "xxx"                    # 表名/主题
DESCRIPTION = "..."             # 中文说明

_SQL = (
    ("CREATE TABLE IF NOT EXISTS xxx ("
     " id TEXT PRIMARY KEY,"
     " created_at TEXT NOT NULL)"),
    ("CREATE INDEX IF NOT EXISTS idx_xxx_created ON xxx(created_at)"),
)

def upgrade(conn):
    for sql in _SQL:
        conn.execute(sql)

def downgrade(conn):
    conn.execute("DROP TABLE IF EXISTS xxx")
```

**关键：必须在 `backend/migrations/runner.py::_load_migrations()` 的 import 清单与元组里登记**，否则迁移根本不会被执行（而且不会报错，你只会发现表不存在）。

### 第 3 步：API 路由

新建 `backend/api/v1/<domain>.py`：

```python
from fastapi import APIRouter, Depends, HTTPException
from auth import get_non_guest_user          # 普通业务：拒绝访客
# from auth import get_admin_user            # 管理操作：仅管理员

router = APIRouter(prefix="/timing", tags=["择时研究"])

@router.get("/strategies")
async def list_strategies(_: dict = Depends(get_non_guest_user)):
    ...
```

**鉴权依赖不能省**。漏了会导致裸访问返回 200，`deploy-smoke.sh` 第 4 组会直接报错，五维审计的 L 维（逻辑清晰）也会扣分。

然后在 `backend/api/v1/router.py` 登记：

```python
from .timing_api import router as timing_router   # v7.5 择时研究
...
api_router.include_router(timing_router)
```

### 第 4 步：导航注册（前端入口的门票）

编辑 `frontend/js/nav-merge-core.js` 的 `NEW_NAV`：

```js
{
  key: 'research', name: '策略研究', iconName: 'flask-conical', group: 'research',
  members: [
    // ... 已有成员
    { key: 'pattern-lab', page: 'research', sub: 'pattern-lab' },   // 新成员加在末尾
  ],
},
```

三条硬约束，改错直接红：

1. **一级恰为 7 个**，键序固定 `strategies / calendar / shortterm / ai / research / ops / system`
2. **单域成员 ≤ 7**（`MAX_VISIBLE_SUBS`），超了顶部标签条会溢出
3. **二级总数变动要同步改断言数量**（`tests/test_release_650_nav.py` 里的 `total === 41`）

### 第 5 步：中文兜底（i18n 缺词时不露 raw key）

同一文件的 `SUB_NAMES`（或等价映射）里补一行：

```js
'research.pattern-lab': '形态匹配',
```

### 第 6 步：页面模板分支

在对应域的 `view-part2.js` 里加分支（`v-else-if` 链，必须在最后一个 `v-else` 之前）：

```html
<div v-else-if="currentSubPage === 'pattern-lab'" class="card">
    <qc-pattern-lab></qc-pattern-lab>
</div>
```

> 为什么放 part2：`view-part1.js` 与 `view-part2.js` 是同一模板的两个片段，`view.js` 做 `part1 + part2` 字符串拼接。新子页追加在末尾，不要插到中间打乱既有顺序。

### 第 7 步：功能组件

新建 `frontend/js/components/<name>.js`：

```js
// 注释写清：消费哪个端点、产出什么、边界在哪
(function () {
  const { ref, computed, onMounted } = Vue;
  const S = () => window.__quantModules.v711;      // 共享层（可选）

  window.__quantComponents = window.__quantComponents || {};
  window.__quantComponents.PatternLab = {
    name: 'qc-pattern-lab',                         // 必须 qc- 前缀
    template: `
      <div class="qc711-panel">
        <qc-state-panel v-if="error" type="error" title="加载失败" :desc="error" @retry="load"></qc-state-panel>
        <template v-else> ... </template>
      </div>`,
    setup() {
      const error = ref('');
      // ...
      onMounted(load);
      return { error, load };                       // ★ 模板用到的每个标识符都必须 return
    },
  };
})();
```

**两条铁律：**

1. **模板里引用的每个标识符，`setup` 的 `return` 里必须存在**。漏一个 → Vue 在 render 期抛错 → **静默丢弃整棵子树**，页面标题正常、内容区全空白、控制台可能没红字。这个坑在历史上造成过「自选列表不渲染」的 P0 故障。
2. **四态（加载 / 空 / 错误 / 有数据）必须有 `qc-state-panel`**，否则 `tests/test_four_state_631.py` 红。

### 第 8 步：main.js 接线

在 `frontend/src/main.js` 的合适位置加 import（页面片段在前，组件在后，都在 `app-logic` 之前）：

```js
import '../js/v711-shared.js'
// ...
import '../js/components/research-page.js'
import '../js/components/pattern-lab.js'      // ← 新增组件放这一带
```

### 第 9 步：子页中文名（回退映射）

`frontend/js/app-logic/workspace.js` 的 `subPageNames`：

```js
'pattern-lab': '形态匹配',
```

漏了会被 `tests/test_v63_m0_gates.py::test_subpage_names_complete` 精确点名。

### 第 10 步：命令面板直达

两处都要加，缺一则 `tests/test_convenience_631.py` 红：

```js
// frontend/js/command-panel-core.js 的 DEFAULT_COMMANDS
{ key: 'open-pattern-lab', label: '打开形态匹配', icon: 'flask-conical', keywords: 'pattern 形态 匹配' },
```

```js
// frontend/js/components/command-panel.js 的 runCommand
if (key === 'open-pattern-lab') { goTab('research', 'pattern-lab'); return; }
```

判据是「7 个一级页的全部子页均有一条命令可直达」。

### 第 11 步：五语包

`frontend/js/locales/{zh-CN,zh-TW,en,ja,ko}.js` 各补同名 key（key 必须五者一一对应，缺词守卫会校验）：

```js
'sub.pattern-lab': '形态匹配',
```

### 第 12 步：样式

优先加到 `frontend/css/themes-pages.css` 末尾，**全部走令牌**：

```css
.qc711-panel { background: var(--surface-card); border: 1px solid var(--border-subtle); border-radius: var(--radius-2); }
.qc711-hint  { font-size: var(--qc-font-size-xs); color: var(--text-secondary); }
```

两条硬线：

- **禁止裸 `font-size: 13px`**，必须用 `var(--qc-font-size-xs|sm|base|md|lg|xl|2xl|3xl)`（`test_type_scale.py` + `test_typography_scale_620.py`）
- **禁止新增裸色值**（`#fff` / `rgb(...)`），令牌化率门禁 A1 要求 ≥ 75%，当前 95.5%，别往下拉

### 第 13 步：补测试

新增 `tests/test_<domain>_v<ver>.py`，至少覆盖：

| 类型 | 内容 |
|---|---|
| 纯逻辑 | 核心算法/特征提取的输入输出（离线、无网络、无 DB） |
| API 契约 | 用 `TestClient` 打端点，断言状态码与关键字段 |
| 边界 | 参数非法 → 400；取不到数据 → 422 且**不落脏数据** |

参考实现：`tests/test_pattern_case_v711.py`（4 项，含"提不到特征时不留空壳"）。

---

## 4. 门禁体系：17 道关卡

**跑法**：`bash scripts/local-ci-gate.sh`（全量） / `--fast`（只 L1）。

| # | 门禁 | 判据 | 典型报错 | 修复动作 |
|---|---|---|---|---|
| 1 | `test_bundle_budget_v534` | 首屏静态源码 ≤ **1,400,000 B**；`app-logic.js` ≤ **104 KB**；全量 dist 由 `scripts/report_bundle_size.py --gate` 兜底 | `首屏源码 JS 超预算` | **优先拆包/按需 import，不要直接提数字**。提数字须在注释写明"只降不升"并列入审核判断点 |
| 2 | 同上 `test_no_generated_bundle_in_src` | 文件名 basename 含 `min` 或 `vendor` 即判为构建产物 | `疑似把构建产物提交进 src` | **改文件名**。别改判据（对真 min.js 仍有效）。已踩过：`timing-radar.js` 因 "ti**min**g" 被误判，改名 `overlay-radar.js` |
| 3 | `test_module_size_630` | 单 py **≤ 700 行** | `超过 700 行` | 按职责拆文件 |
| 4 | `test_type_scale` / `test_typography_scale_620` | 禁止 CSS 裸 `font-size: Npx` | `硬编码字号` | 映射到 `var(--qc-font-size-*)` |
| 5 | `test_four_state_631` | `PAGES` 里每个子页必须有空态+错误态标记 | `模板新增分支未登记` | 补 `PAGES`；若四态由子组件承载，登记到 `STATIC_SUBPAGES` 并写明原因 |
| 6 | `test_convenience_631` | 每个子页有命令直达 + 每条命令有 `runCommand` 分支 | `以下子页无命令面板直达入口` | 第 10 步 |
| 7 | `test_release_650_nav` | 一级 7 个、键序固定、`MAX_VISIBLE_SUBS=7`、二级总数 | `38 个旧二级页应全部登记, 实际 41` | 同步改断言数量（这是**允许**改的，因为二级页数量本就该增长） |
| 8 | `test_v63_m0_gates` | `subPageNames` 覆盖全部子页 | `subPageNames 漏配: [...]` | 第 9 步 |
| 9 | `test_behavior_parity_630` | 组件指纹（`template_len` / `template_sha` / `classes` / `icons`）与基线一致 | `frontend_components_630 指纹变更` | `QC_PARITY_REGEN=1 pytest tests/test_behavior_parity_630.py` 重建基线，并在提交信息里说明"只新增未改动" |
| 10 | `test_frontend_consistency` | 样式一致性 / 未定义类 / 令牌无硬编码 | 见具体断言 | 按提示改 |
| 11 | `test_version_governance_610` + `bump_version --check` | 5 类来源版本一致（APP_VERSION / README / HANDOVER / tag / 提交前缀） | `版本不一致` | `python scripts/bump_version.py <新版本>` |
| 12 | `scripts/five_dim_audit.py` | A/C/E/L/O 五维，无 FAIL | `C1 新功能前端可达性 fail` | 补前端消费（`FRONTEND_MARKERS` 里的路由片段必须在 `frontend/js` 或 `frontend/src` 出现） |
| 13 | `frontend/scripts/check-templates.js` | 每个组件模板能被 `@vue/compiler-dom` 编译 | `failed=1` | 检查标签闭合 / 属性引号（这是唯一能在构建期发现"静默白屏"的手段） |
| 14 | `test_pattern_no_lookahead` · `scripts/ci/gate-pattern-no-lookahead.sh` | 截断到 T 日重算，T 日及之前的形态信号必须与全量逐根 **diff=0** | `未来函数: N 处不一致` | 算子里用了 T 之后的数据，改回因果窗口；不准放宽判据 |
| 15 | `test_pattern_oracle` · `gate-pattern-oracle.sh` | 核心 8 形态与 `pandas-ta-classic` 的 `cdl_pattern` 方向一致率 **100%** | `一致率 xx% < 100%` | 先核 OHLC 顺序与周期口径，再动算子 |
| 16 | `gate-pattern-copy.sh` | 文案禁词（保证/必涨/稳赚）与冒名（不得称「同花顺 GS」） | `出现禁词` | 改文案；自研信号统一叫「趋势拐点信号」 |
| 17 | `gate-pattern-visual.sh` | 标注规则静态校验（方向色、缩写映射、同根合并、缩写必须来自 catalog） | 见断言 | 改 `frontend/js/pattern-marks.js` |

### 4.1 五维审计怎么用

```bash
<ops venv>/bin/python scripts/five_dim_audit.py            # 终端输出
<ops venv>/bin/python scripts/five_dim_audit.py --md docs/QUALITY-AUDIT-v<ver>.md   # 写报告
```

五维与权重：**美观 A / 便捷 C / 高效 E / 逻辑清晰 L / 方便运维 O，各 0.2**。
当前基线：**100.0 / PASS（FAIL 0 / WARN 0）**。任何一维掉 FAIL 都必须在本版修完，不能带着 FAIL 发版。

关键检查项（改动前先知道）：
- `A1` 设计令牌覆盖率 ≥ 75%（现 95.5%）
- `C1` 新功能前端可达性：域清单从 APIRouter 注册 / OpenAPI tag **自动发现**，已交付域须 **100% 可达**（现 44/44）；待接入域显式标注，不再「不登记即恒绿」
- `L2` 迁移连续性（版本号不许跳号/重复）
- `O2` 启动自检项数

**单一来源（v7.52 FR-752-A02 / D01，均「只降不升」）**：
- 分层豁免：`tests/parity_golden/layer_exemptions.json` —— 存量 7 行逐条附因，`max_exemptions=7`；扫描 `backend/` 非 `api/` 目录的 `from api.v1|v3` / `import api.v1`，组合根 `backend/main_new.py` 豁免；新增越界 import 即红（`tests/test_architecture_boundary.py`）。
- C1 域排除：`scripts/five_dim_audit.py::DOMAIN_EXCLUSIONS` —— 14 项逐条附因，`MAX_DOMAIN_EXCLUSIONS=14`；域清单由 `discover_frontend_domains()` 从路由注册 / tag 自动发现，比对逻辑不变；新域优先接前端，不得靠加 exclude 换绿。

### 4.2 上线前必跑

```bash
# 全量门禁
bash scripts/local-ci-gate.sh

# 部署冒烟（独立端口，验完自动关停）
bash scripts/deploy-smoke.sh --port 8020

# 五维复检
<ops venv>/bin/python scripts/five_dim_audit.py --md docs/QUALITY-AUDIT-v<ver>.md
```

三项全绿 + 验收文档写完，才算交付。

---

## 5. 九个坑（踩了就白干）

### 坑 1：模板写错标签 = 整块静默消失

构建期（vite）**不校验字符串模板语法**。写错一个闭合标签，Vue 在运行时静默丢弃整棵子树：页面标题在、内容区空白、可能没有任何红色报错。

**防御**：每次改模板后跑 `node frontend/scripts/check-templates.js`，或直接 `local-ci-gate.sh --fast`。

### 坑 2：`setup` 漏 return 一个标识符

同样表现为整块静默消失。模板里出现的每个 `xxx` 都必须在 `setup` 的 `return` 对象里。

**防御**：新增状态时，先写 `return`，再写模板。

### 坑 3：组件文件名含 `min` / `vendor`

`test_no_generated_bundle_in_src` 按 basename 判定构建产物。`timing-radar.js` 曾因 "ti**min**g" 被拦。

**防御**：新组件名避开 `min` / `vendor` 子串。

### 坑 4：迁移写了但没登记

`backend/migrations/_00NN_x.py` 建好了，忘了加进 `runner.py::_load_migrations()` → 表不存在，且**没有任何报错**。

**防御**：写完跑 `python -m pytest tests/test_migrations.py -q`，它会校验清单一致性。

### 坑 5：改了源码没重建前端

`frontend/dist/` 是入库的，后端直接服务它。改 `frontend/js/**` 后不重建，浏览器拿到的还是旧代码。

```bash
cd frontend && node node_modules/vite/bin/vite.js build
```

首次构建若报 `Permission denied`（vendored 二进制丢失执行位）：

```bash
chmod +x node_modules/.bin/* node_modules/@esbuild/linux-x64/bin/esbuild
```

**验证构建是否成功**：重建后 `git status --short` 应为空 —— 说明产物 hash 与仓库内已跟踪的一致（构建可复现）。若出现 `dist/` 变更，说明源码确实变了，需要一起提交。

### 坑 6：`apiFetch` 只认 JSON

`core.js::apiFetch` 会按 JSON 解析响应体。**text/csv 与 text/html 端点会让它抛解析错**。

**防御**：导出类端点走原生 `fetch` + `blob`。参考 `exec-plans-panel.js`（CSV 导出）与 `stock-report-panel.js`（HTML 报告）。

另外 `apiFetch` 遇 **401 会清 `quant_token` 并 `location.reload()`** —— 调试时看到"页面自己刷新了"通常是这个。

### 坑 7：`wsl bash -lc` 吞变量

在 WorkBuddy 的 `wsl bash -lc '...'` 里，`$var`、`$(...)`、反引号会被外层提前展开/吞掉，表现为循环变量为空、`chmod: cannot access ''`、`unexpected EOF`。

**防御**：多步命令**落盘成 `.sh` 文件**再执行：

```bash
wsl bash -lc 'tr -d "\r" < /tmp/x.sh > /tmp/x2.sh && bash /tmp/x2.sh'
```

`tr -d "\r"` 是为了去掉 Windows 侧写入带进来的 CRLF。

### 坑 8：Edit 工具改 WSL 文件可能"报成功但没落盘"

**防御**：改完必须 `grep` 关键行复核。UNC 路径（`//wsl.localhost/...`）编辑偶发 `ModifyBackup failed`。

### 坑 9：端口 8000/8001 被别的项目占用

本机曾长期被 QuantMind 的 docker 栈占用，导致 `/api/health` 返回的是别的应用。

**防御**：起服务前先确认

```bash
curl -s http://127.0.0.1:8001/api/health | head -c 120
# 应含 "version": "7.11.0"；若返回 {"message":"..."} 就是别人占着
```

---

### 坑 10：把被测对象自己 mock 掉 = 那条路径零覆盖

`tests/test_pattern_api.py` 为了不联网，把 `patterns.service._load_frame` 整个用 `monkeypatch` 换掉。
结果：`_load_frame` 里的真实取数、列映射、周期聚合**一行都没被执行过**，CI 全绿，而线上 `/api/market/frames/*`
因为 `frames/service._load` 里一个 `from ..periods` 越界导入**全量降级**（v7.40 真实事故）。

**纪律**：只 mock **外部边界**（网络/数据源/时钟），被测函数自身必须真跑。
判据：新增 API 都要有一条「保留真实组装逻辑、只替换数据源」的测试
（见 `tests/test_service_load_paths.py`，4 条，只打桩 `dsm.get_kline_data`）。
自检方法：把 bug 改回去，测试必须立刻变红——不会红就说明测的是假东西。

### 坑 11：跨机部署时，bundle 必须在「含目标提交」的仓库里生成

给 ubuntu 推代码走 `git bundle`（内网 GitLab 从那台不可达、GitHub fetch 超时）。
第一次在 `quant-calendar-ops` 仓库里跑 `git bundle create ... d6323b2b..master`，
而 ops 当时还没同步 bump 提交 → 包里 `master` 只到 `5912fe05`，
`reset --hard` 完看版本号还是 7.39.0，白跑一趟。

**纪律**：bundle 在**包含目标提交的仓库**里生成（本次应在 dev 生成），
打完先 `git bundle verify <file>` 看它声明的 `refs/heads/master` 是不是你要的 sha，再传。
传完两端 `sha256sum` 对比，再 `git fetch <bundle> master` + `reset --hard FETCH_HEAD`。

## 6. 现有能力清单（先查再写，避免重复造）

### 6.1 后端已交付的域（57 个 router）

| 域 | 主要端点 | 交付版本 |
|---|---|---|
| 行情 | `/api/market/*`（K线/大盘/数据源/WS） | v6.x |
| 日历 | `/api/calendar/*`、`/api/views/*` | v6.x |
| 自选 | `/api/watchlist/*`、`/api/groups/*` | v6.x |
| AI 评估 | `/api/ai/*`、`/api/chat/*` | v6.x |
| 短线 | `/api/shortterm/*`（三池/天梯/龙虎榜/竞价/热榜/异动） | v5.2 / v6.9 |
| 形态与信号 | `/api/market/patterns/*`（61 形态+`catalog`+`batch`）、`/api/market/frames/*`（5 框架）、`/api/market/strength/*`（RS/拐点/敏感性）、`/api/market/research/*`（波浪/威科夫/筹码/VSA） | v7.40–v7.44 |
| 研究 | `/api/research/*`（行业强度/情绪脉冲/拓扑/共振/财务/PIT/回测） | v7.0~v7.3 |
| DWH | `/api/dwh/*`（DuckDB 面板） | v7.0 |
| 五维评分 | `/api/strategies/*/score` | v7.4 |
| 择时 | `/api/timing/*`（策略/评估/市场状态） | v7.5 |
| 形态匹配 | `/api/pattern/*`（案例库/四维匹配/从标的提特征） | v7.6 |
| 参数治理 | `/api/strategies/*/lock`、`/lock/audit` | v7.7 |
| 执行 | `/api/execution/plans*`、`/api/strategy-execution/*` | v7.8 |
| 五维报告 | `/api/reports/stock/{symbol}` | v7.9 |
| 策略市场 | `/api/marketplace/*` | v7.10 |
| 运维 | `/api/health`、`/metrics`、`/api/system/*`、`/api/jobs/*`、`/api/audit/*` | v4.x~v6.x |

### 6.2 前端已建的能力基座

- **导航**：7 域 41 二级页（`nav-merge-core.js`）
- **命令面板**：40+ 条命令 + 快捷键（`command-panel-core.js`）
- **四态**：`qc-state-panel`
- **虚拟滚动**：`virtual-list.js`（长列表必须用）
- **设计令牌**：`tokens.css`（颜色/字号/间距/圆角，明暗双套）
- **i18n**：五语包 + 缺词守卫
- **共享取数层**：`v711-shared.js`（`api()` / `post()` / `pct()` / `num()` / `stateLabel()`）
- **撤销栈**：`undo-core.js`（破坏性操作 5s 可撤）
- **请求竞态治理**：`request-core.js`（stale guard / dedupe / abort）

---

## 7. 技术债与建议的下一步

### 7.1 已登记、待处理

| 项 | 性质 | 建议 |
|---|---|---|
| 首屏源码 JS 预算 1,400,000 B（`test_bundle_budget_v534.py:52` 唯一事实源） | **架构债** | 新面板走**按需 import / 路由分包**，预算只降不升；v7.42 已核清并删除旧债表中的过时数字，统一到门禁真值 |
| ~~五维 C1 用字符串包含判定前端可达性~~ | **已修复**（v7.42 核清） | `five_dim_audit.py:114-210` 已是「后端真实路由 × 前端路径字面量」结构化比对（`_api_routes`/`_frontend_paths`/`_match_frontend`），非子串误命中；旧债表描述停留在 v7.9，已作废 |
| 组件指纹基线 `frontend_components_630.json` 全量重建 | 可追溯性弱 | 改增量记录（只记变更项） |
| `guest/guest` 默认口令告警 | 安全 | 改密 / 禁用访客 / 显式接受 |
| 远程 GitHub CI 未触发（本地等价门禁为准） | 流程 | 凭证配好后补跑一次，确认与本地一致 |
| `e2e` / `network` 用例未跑（4 deselected） | 覆盖缺口 | 有浏览器环境时跑 `-m e2e` |

### 7.2 建议的功能方向（PRD 无后续规划，需先补 PRD）

1. **按需分包**（先还债再加功能）：把六个 v7.11 面板改成 `defineAsyncComponent` + 路由级 chunk，预算回落到 1.5 MB 以下。
2. **执行域接券商**：目前只做计划与回填，不接实盘通道（刻意保守）。接之前先补风控与幂等。
3. **因子库扩容**：在 `backtest_lab` 加因子注册，而不是调参（README 路线图已列）。
4. **PostgreSQL 存储后端**：README 路线图已列，可选替代 SQLite。
5. **形态匹配扩维**：v7.6 是四维（趋势结构 / KDJ 状态 / 量能形态 / 价格形态），可加"资金流 / 板块联动"维度。

---

## 8. 命令速查

```bash
DEV=/home/evergreen/quant-calendar/quant-calendar-dev
OPS=/home/evergreen/quant-calendar/quant-calendar-ops
PY=$OPS/.venv/bin/python

# ---------- 质量 ----------
bash $DEV/scripts/local-ci-gate.sh --fast     # L1 静态（10s）
bash $DEV/scripts/local-ci-gate.sh            # 全量（5~6min）
bash $DEV/scripts/local-ci-gate.sh --no-cov   # 全量不统计覆盖率
bash $DEV/scripts/deploy-smoke.sh --port 8020 # 部署冒烟
bash $DEV/scripts/deploy-smoke.sh --base http://127.0.0.1:8000  # 只验已运行实例
$PY $DEV/scripts/five_dim_audit.py            # 五维审计
$PY $DEV/scripts/five_dim_audit.py --md docs/QUALITY-AUDIT-v<ver>.md

# ---------- 单点排查 ----------
$PY -m pytest tests/test_<x>.py -q            # 单个测试文件
$PY -m pytest tests/ -k "pattern" -q          # 按关键字
$PY -m pytest tests/ -m "not e2e and not network" -q   # CI 同口径
QC_PARITY_REGEN=1 $PY -m pytest tests/test_behavior_parity_630.py  # 重建指纹基线
node $DEV/frontend/scripts/check-templates.js  # 模板编译（checked=N failed=0）

# ---------- 前端构建 ----------
cd $DEV/frontend && node node_modules/vite/bin/vite.js build

# ---------- 启动 ----------
cd $DEV && PORT=8001 $PY -m backend.main_new          # dev
cd $OPS && PORT=8000 .venv/bin/python -m backend.main_new   # ops

# ---------- 版本 ----------
$PY scripts/bump_version.py --check           # 校验 5 类来源一致
$PY scripts/bump_version.py 7.12.0            # 升版本（连带 README / HANDOVER）

# ---------- 同步 ----------
cd $DEV && git add -A && git commit -m "..." && git push origin master
cd $OPS && git fetch ../quant-calendar-dev master -q && git reset --hard FETCH_HEAD -q
```

---

## 9. 交付一个版本的完整动作序列

按 v7.4~v7.11 的实际做法，一个中版本（`v7.X.0`）的收尾是这样的：

1. **功能落地** —— 按第 3 节的 13 步逐层实现
2. **补测试** —— 新域至少 3 类用例（纯逻辑 / API 契约 / 边界）
3. **全量门禁** —— `local-ci-gate.sh`，把红的一项项修到全绿
4. **前端重建** —— 确认 `git status` 干净（产物可复现）
5. **部署冒烟** —— `deploy-smoke.sh --port <临时端口>`，必须 PASS
6. **五维复检** —— 生成 `docs/QUALITY-AUDIT-v<ver>.md`，必须 PASS
7. **写验收文档** —— `docs/ACCEPTANCE-v<ver>.0.md`，含：本版定位 / FR 对应 / 测试结果 / 连带暴露的问题 / 部署冒烟证据 / 终态门禁证据 / 交审判断点
8. **提交** —— 代码一个 commit，验收证据一个 commit（便于回溯）
9. **同步 ops** —— `git fetch` + `reset --hard`，确认 0 脏文件
10. **交审** —— 汇报时把"没做到的"和"需要裁定的"明确列出来，不虚报

**纪律**：验收文档里凡是没跑的项目，明确写"未触发，原因 X"，不要留空让人误以为跑过了。

---

## 10. 找谁 / 看哪里

| 想了解 | 去处 |
|---|---|
| 版本历史明细 | `docs/CHANGELOG.md` |
| 各版怎么验收的（含实测数字） | `docs/ACCEPTANCE-v<ver>.0.md` |
| v7.5~v7.11 七版审核入口 | `docs/REVIEW-PACKAGE-v7.5-v7.11.md` |
| 设计系统（字号/颜色/间距/组件规范） | `docs/DESIGN-SYSTEM.md` |
| 回测口径为何改、影响面 | `docs/BACKTEST-RECALIB-v7.11.0.md` |
| 部署与故障排查 | `DEPLOYMENT.md` |
| 产品迭代规划（v7.4~v7.10） | `docs/PRD-7.X.X.md` |
| 架构与数据源说明 | `README.md` + `docs/wiki/` |

---

## 11.1 FR-751-U01 长等待分档反馈 · 单一来源登记（v7.51）

> 只有这一处定义；改阈值/文案/端点清单必须改下表所列文件，禁止页面级裸字符串。

| 单一来源项 | 文件 | 导出 |
|---|---|---|
| 三档阈值（1500/5000ms）、文案表、慢端点清单、视图模型、追踪器 | `frontend/js/wait-feedback-core.js` | `THRESHOLDS` / `COPY` / `ENDPOINTS` / `buildWaitView` / `createWaitTracker` |
| 全局等待注册表 + fetch signal 接线（复用 request-core guard） | `frontend/js/wait-feedback-ui.js` | `window.__quantWait` / `QuantWaitFeedback.wrapFetch` |
| 渲染组件（setup return 锁死模板标识符） | `frontend/js/components/wait-feedback.js` | `qc-wait-feedback`，`/@cancel/` → `cancel-wait` |
| 反馈样式（全令牌，加载态 max-height 仍 150px） | `frontend/css/components.css` 的 `.qc-wait-feedback` 段 | — |
| 判据与 DOM 断言探针 | `tests/test_wait_feedback_751.py`、`tests/wait_feedback_probe.js` | Node SSR + 注入时钟/网络，CI 稳定 |

三端点 key（与 PRD §5.1 E01 慢端点清单一一对应）：`merrill-clock/correction`、`network/preview`、`market/overview`。
本 FR **只测等待反馈，不测响应时长**；后端提速归 FR-750-E01 / FR-751-E01/E02/E03/I01。

---

## 11.2 FR-752 前端架构护栏 · 单一来源登记（v7.52）

| 单一来源项 | 文件 | 事实 / 导出 |
|---|---|---|
| 首屏硬预算与 WARN 线 | `tests/test_bundle_budget_v534.py` | `FIRST_SCREEN_JS_BUDGET = 1,400,000 B`（只降不升）；`FIRST_SCREEN_JS_WARN = 1,395,000 B`（超 WARN 输出 `::warning::` 但 PASS） |
| 组件自动发现 / 模板标识符交叉校验 | `frontend/scripts/check-setup-exposure.js` | 组件集合自动发现，与 `behavior_parity.js_component_fingerprints()` 同源；历史组件 WARN 一个版本，新增组件差集非空退出 1；`--json` 供门禁比对 |
| 新增组件登记清单 | `tests/parity_golden/component_allowlist.json` | 只登记 `current - golden` 的新增项且必须附 `reason`；条目数只降不升，不得与已有组件模板同提交改动 |
| 存量基线 | `tests/parity_golden/frontend_components_630.json` | 41 项 = v7.52 前存量；当前实测 42 项（另有 7.51 `WaitFeedback` 已登记豁免） |

已知留痕：`WaitFeedback`（FR-751-U01，7.51 已验收）目前是 `src/main.js` 静态 import、实际占用首屏源码，按 allowlist 存量豁免不追责；首屏余量 <5KB 时须按 FR-752-A03 懒加载通道拆分。

## 11.3 FR-754 UI 文案与静态门禁 · 单一来源登记（v7.54）

| 单一来源项 | 文件 | 事实 / 接口 |
|---|---|---|
| 降级 reason 文案 | `frontend/js/degraded-copy.js` | `REASONS` / `ENDPOINTS` / `formatDegradedNotice()` / `fromFreshness()`；提示固定含 reason code + 来源 + 截至时间；`REALTIME_DEGRADED_TEXT` / `REALTIME_FALLBACK_TEXT` 由本表导出，core.js 不再持裸字符串 |
| 四态文案表 | `frontend/js/state-copy.js` | `loading/empty/error/offline/degraded × 5 语`；`flat(locale)` 供 `frontend/js/locales/*.js` 委托，`state-panel-core.js` 默认值亦取自本表 |
| 后端新鲜度契约 | `degraded-copy.js::fromFreshness()` | 只读 `freshness.holdings.stale/as_of/reason` 与 `freshness.timing_signal.stale/as_of/reason/empty/code`（与 FR-754-D01 同源，禁止另造字段名） |
| 键盘可达矩阵探针 | `tests/a11y_keyboard_probe.js` + `tests/test_a11y_keyboard_750.py` | 14 套运行期主题 × 4 项 WCAG 判据；`QC_A11Y_CSS_DIR` 支持注入式改坏即红；无浏览器依赖，随 `gate:unit` 阻塞 |
| 空间效率静态审计 | `tests/space_probe.js` + `tests/test_ui_space_audit_754.py` | 拉伸率 ≤1.2 / 无效空白卡 0；输出 `reports/ui-audit/space-latest.json`；`QC_SPACE_CSS_DIR` 注入 `min-height:280px` 必红 |
| 组件指纹同步 | `tests/parity_golden/frontend_components_630.json` | 7.54 `QC_PARITY_REGEN=1` 重建后 42 项；`component_allowlist.json` 同步清空（`WaitFeedback` 已入 golden） |

装配顺序（`frontend/src/main.js`）：`degraded-copy.js` → `state-copy.js` → `core.js` → 状态面板；新增文案只改上表两处，禁止在页面模板写 `title="中文"` / `desc="中文"`。

---

## 11.3 FR-753 测试可信化 · 单一来源登记（v7.53）

> 阈值/取值口径只在此表登记；改动必须改表列文件，禁止在 gate 脚本里另写一套。

| 单一来源项 | 文件 | 事实 / 导出 |
|---|---|---|
| 增量覆盖率阈值（通用 ≥60% / 核心 ≥70%） | `scripts/check_diff_coverage.py` | `DEFAULT_THRESHOLD = 60`、`CORE_THRESHOLD = 70`；FR-753-T01 只接线不改判据（PRD O-Q3 建议的 ≥70% 已由核心模块口径覆盖） |
| 接线命令 | `scripts/ci/gate-unit.sh`、`scripts/local-ci-gate.sh` | `python scripts/check_diff_coverage.py --cov coverage.json --diff-file changes.diff --gate --json reports/diff-coverage.json` |
| diff 基线 | `scripts/ci/gate-unit.sh` | PR 用 `GITHUB_BASE_REF`，其它触发用 `HEAD`；`changes.diff` 由脚本单点生成 |
| 报告 6 项字段与取值口径 | `tests/conftest.py` | `QC_META_KEYS` / `QC_QA_PROJECT=quant-calendar` / `DUT=ci-ubuntu\|win-local\|linux-local` / `LINK=gate:unit/<模块>` / `CASE_ID=<文件>::<用例>` / 值 ≤40 字符 |
| RUN_ID 唯一生成 | `tests/conftest.py::_qc_run_id()` | CI run id(`GITHUB_RUN_ID`/`CI_RUN_ID`/`QC_RUN_ID`) + UTC `YYYYmmddTHHMMSSZ`，进程内缓存一次 |
| SW_BUILD 唯一生成 | `tests/conftest.py::_qc_sw_build()` | `git rev-parse HEAD` 短哈希 + `backend/main_new.py::APP_VERSION` |
| 双写输出路径 | `tests/conftest.py` + `scripts/ci/gate-unit.sh` | sidecar `reports/qa-metadata.json`（`QC_QA_METADATA_JSON`），junitxml `reports/junit-unit.xml`（`QC_JUNIT_XML`，逐用例 `record_property`） |
| 报告校验门禁 | `scripts/ci/gate-report-metadata.sh` | 唯一实现 6 项齐全/≤40 字符/RUN_ID 格式/SW_BUILD 格式/凭据扫描/junitxml properties |
| flaky 清单 | `pyproject.toml::[tool.qc_753.rerunfailures]` + `tests/conftest.py::_qc_write_flaky_report()` | `max_reruns=1`、`output=reports/flaky-report.json`；字段 `SW_BUILD`/`RUN_ID` 复用 T02 单一来源 |
| WIN-ENV 假红灯 | `tests/conftest.py::WIN_ENV_XFAILS` + `docs/07_testing/local-known-failures.md` | 3 条；仅本地 Windows 施加 xfail(strict=False)，CI 不施加 |

---

## 11.4 FR-754-D01 数据新鲜度 API 消费 · 单一来源登记（v7.54）

> `stale/as_of/reason` 三字段只在 reliability 模块定义一次，API 端点只透传，禁止另造第二套口径。
> 与 FR-750-O02（ops 告警侧）共用同一数据源：freshness 资产注册表 + status_summary + stale_zombie_report。

| 单一来源项 | 文件 | 导出 / 事实 |
|---|---|---|
| 三字段契约 `{stale: bool, as_of: str\|null, reason: str\|null}` | `backend/reliability/heal.py` | `stale_contract(asset_id, now=None, calendar=None, cycle=None)`；状态取 `reliability.freshness.status_summary()` 的 item，`as_of` 取该 item 的 `latest_date`（age 资产回退 `last_update`），`reason` 逐字复用 `stale_zombie_report(cycle)` 或按 `ASSET_PIPELINE_OWNER` 组装；`status != 'fresh'` 即 `stale=True`（missing/unknown 同） |
| 择时信号空态 | `backend/reliability/heal.py` | `timing_signal_contract()` 复用上契约 + `empty` / `code`；`TIMING_SIGNAL_EMPTY_CODE = "TIMING_SIGNAL_MISSING"` |
| API 透传载荷唯一组装处 | `backend/reliability/heal.py` | `api_freshness_payload()` 返回 `{"holdings": {...}, "timing_signal": {...}}`；异常时保守标 `stale=True` 不 500 |
| 高频消费端点（只新增字段，不改既有响应结构） | `backend/api/v1/views.py::view_status`、`backend/api/v1/focus.py::get_focus_results` | 响应新增 `freshness`（view 顶层 / focus 的 `data` 内），两处均调用同一 `api_freshness_payload()` |
| 判据与对拍证据 | `tests/test_stale_api_754.py`、`D:/MyCoding/QuantCalendar/.workbuddy/eval/run-754-backend.log` | 6 用例；红→绿；10-20→12-18 刷新对拍 `stale` true→false |

前端 UI 显示（FR-754-U01/U02）由 ui-designer-2 负责，按上表字段名 `freshness.holdings.stale/as_of/reason` 与 `freshness.timing_signal.empty/code` 衔接；backend 不改 `frontend/*`。

## 11.5 FR-755 运维韧性（O01 告警通道可观测 / O02 部署清单一致性 / O03 运行噪声）· 单一来源登记（v7.55）

> 阈值/状态文件/脚本/过滤规则只在下表定义一次；改动必须同步本表与 `tests/test_*755*.py`。

| 单一来源项 | 文件 | 导出 / 事实 |
|---|---|---|
| 告警通道故障阈值（24h / 3 轮）与状态文件 | `backend/reliability/alerts.py` | `ALERT_CHANNEL_FAILURE_SECONDS = 86400`、`ALERT_CHANNEL_FAILURE_ROUNDS = 3`；状态落 `DATA_DIR/alert_channel_state.json`；`channel_state()` 只读，`reset_channel_state()` 测试/排查用 |
| 巡检 `cycle_id` 生成与透传 | `backend/reliability/alerts.py::new_cycle_id()`；`heal.run_cycle(cycle_id=...)` 缺省自动生成并返回 `cycle_id` | `heal` 日志 `[heal] cycle_id=...`、`alerts` 日志 `... (cycle_id=...)`、`scheduler/_core_health.py` detail 均带同一 id |
| 「告警通道故障」事件 | `backend/reliability/alerts.py::_emit_channel_fault()` | `logger.critical` + `events.log_system_notice(channel="alert_channel_fault")`（落 `event_delivery_log`，`/api/alerts/history` 同源可查） |
| 部署清单三方一致只读校验 | `scripts/verify_deploy_manifest.py` | `git_commit↔git HEAD`；`version↔APP_VERSION↔/api/health.version`；退出码 0/1/2；只读、不连远端 |
| qc-service 版本化脚本 | `scripts/qc-service.sh` | `QC_SERVICE_VERSION="1.0.0"`；`<dev\|ops> <start\|stop\|restart\|status>`；按端口定位 PID、status 带 health |
| 运行噪声过滤（Proactor `ConnectionResetError [WinError 10054]`） | `backend/reliability/loop_noise.py` | `is_proactor_reset` / `make_loop_exception_handler` / `ProactorNoiseFilter` / `install()`；由 `reliability/checks.py::run_checks()` 启动时安装 |
| `get_metrics()` error_rate 口径 | `backend/api/v1/system.py` | 只统计 HTTP 5xx（`record_request` 由中间件写入）；事件循环回调异常不经中间件 → **不计入 error_rate** |
| 只读核对结论（HEAD/APP_VERSION/清单/首屏/回滚锚点） | `docs/OPS-CONSISTENCY-v7.55.md` | 一次只读记录；真实回滚演练需大师授权，未执行 |

判据与证据：`tests/test_alert_channel_755.py`、`tests/test_deploy_manifest_755.py`、`tests/test_runtime_noise_755.py`；归档 `D:/MyCoding/QuantCalendar/.workbuddy/eval/run-755-ops.log`。

---

## 11.6 FR-756-I01 AI 降级口径与请求耗时联动 · 单一来源登记（v7.56）

> 前缀/降级原因/record 组装各只有一处定义；改动必须同步本表与 `tests/test_ai_metrics_756.py`。
> 本 FR **未改中间件**：`backend/main_new.py` 既有的 `metrics.record_request(...)` 覆盖全部请求，AI 分流在 metrics 内部完成。

| 单一来源项 | 文件 | 导出 / 事实 |
|---|---|---|
| AI 端点前缀（请求级耗时口径范围） | `backend/metrics.py` | `AI_PATH_PREFIX = "/api/ai"` + `is_ai_path(path)`（按路径边界匹配，`/api/ai/evaluate/000001.SZ`、`/api/ai/chat/*` 同命中；`/api/ai2/x` 不命中） |
| AI 请求级耗时序列与聚合 | `backend/metrics.py` | `_ai_request_times` 只在 `record_request()` 内对 `is_ai_path(path)` 追加；`ai_request_usage()` → `{requests, avg_ms, p95_ms}`（与 `ai_usage()` / `slo_report()` 同源 p95 语义 `int(0.95*n)-1`） |
| `/metrics` AI 请求级指标 | `backend/metrics.py::_ai_metrics()` | `quant_ai_requests_total`（counter）、`quant_ai_request_latency_avg_seconds` / `quant_ai_request_latency_p95_seconds`（gauge，秒）；空窗口输出 0。与 LLM 调用级 `quant_ai_latency_*` 是两条独立序列 |
| 降级原因取值（fallback_reason 四档） | `backend/ai_eval/_eval_core.py` | `FALLBACK_REASON_NONE=""`、`FALLBACK_REASON_LLM_FAILED="LLM 全部模型评估失败"`、`FALLBACK_REASON_NO_MODEL="无可用 AI 模型"`、`FALLBACK_REASON_BUILTIN="LLM 不可用，回退内置评分引擎"`；取值规则 `_build_fallback_reason(result)`（按 `result.level` / `result.provider` 前缀 `内置引擎` 判定） |
| 降级判定 | `backend/ai_eval/_eval_core.py::_is_degraded_result(result, fallback_reason)` | `bool(fallback_reason) or level in ("评估失败","无可用模型")`；内置评分回退同样 `degraded=True`（不是 LLM 评估） |
| 评估记录 record 唯一组装处 | `backend/ai_eval/_eval_core.py::_build_ai_record(...)` | LLM 路径（`evaluate_stock`）与内置评分路径（`evaluate_stock_builtin`）共用；`degraded` / `data_gaps` / `fallback_reason` 三字段只在此产出 → 两路径结构键集恒等，对拍仅 `fallback_reason` 不同 |
| 内置评分回退记录 | `backend/ai_eval/_eval_core.py::evaluate_stock_builtin(code, name, market_data)` | 纯计算（不写历史/缓存/用量）；**不改变** `evaluate_stock` 既有「全部模型失败 → level=评估失败」口径 |
| 判据与证据 | `tests/test_ai_metrics_756.py`（13 用例）、`.workbuddy/eval/run-756-backend.log`、负向注入驱动 `.workbuddy/eval/_inject_756.py` | 三注入（移除 p95 输出 / 移除 fallback_reason / 去掉前缀守卫）均改坏即红 |

---

## 11.7 FR-757-S01 第二弱口令与日志安全评估 · 单一来源登记（v7.57）

> 本 FR **只读评估**：未改密码 / 未改 `.env` / 未改业务代码；改动本表任一项必须同步 `tests/test_security_757.py` 与 `docs/SECURITY-ASSESSMENT-v7.57.md`。

| 单一来源项 | 文件 | 导出 / 事实 |
|---|---|---|
| 默认弱口令哨兵（V4.1 兜底识别用） | `backend/config.py:62` | `Settings.KEY_VIEW_PASSWORD: str = "admin123"`；`.env` 的 `KEY_VIEW_PASSWORD` 可覆盖（当前仓库 `.env` **无**该键 → 兜底生效） |
| 兜底拒绝规则 | `backend/secret_utils.py:42-50` | `verify_key_view_password()`：空口令拒绝；`os.environ.get("KEY_VIEW_PASSWORD") is None and settings.KEY_VIEW_PASSWORD == "admin123"` → `return False`；否则 `hmac.compare_digest` |
| 端点与鉴权闸 | `backend/api/v1/system.py:243-244` | `POST /api/system/reveal-secret`，`Depends(get_admin_user)`（`backend/auth.py:124-134`：非 admin → 403；`get_current_active_user` 未登录 → 401；角色以服务端用户库为准） |
| 失败审计行（只记 target） | `backend/api/v1/system.py:254` | `logger.warning("密钥查看密码校验失败: target=%s", target)`；成功路径零日志，密钥不落日志 |
| 默认口令启动告警（日志中唯一口令字面来源） | `backend/user_manager.py:212-225` | `default_password_warning()` → `admin/admin`、`guest/guest` 两条横幅（既有设计，7.50 S01 已知接受） |
| 判据与证据 | `tests/test_security_757.py`（20 用例）、`docs/SECURITY-ASSESSMENT-v7.57.md`、`.workbuddy/eval/run-757-security.log` | 判据① 匿名 401 / guest 403 / 角色伪造 403 / admin+`admin123` 未显式配置 → `success:false`；判据② 15 文件 22.7 MiB 扫描：`webhook_url`/`admin123`/`KEY_VIEW_PASSWORD`/飞书 hook/JWT/`sk-`/`.env` 4 个凭据值 全 0 命中，唯 `admin/admin`+`guest/guest` 各 36 行均匹配启动横幅模板（0 越界，白名单守卫 `test_default_credential_mentions_are_only_startup_banner`） |

---

## 附：一句话总结这个项目的开发范式

> **契约先行，门禁兜底。** 导航结构、组件注册、鉴权注入、迁移清单、i18n key —— 每一层都只有一个"单一来源"，改动必须顺着单一来源走；而 13 道门禁的作用是：**当你不小心绕过了单一来源，它会在本地就把你拦住，而不是等用户打开页面看到白屏。**
