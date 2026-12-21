# v7.57.0 发版时序与回滚预案（方案 · 待授权 · 待执行）

> **文档性质**：本文件是**方案与证据索引**，不是发版执行记录。全文采用「方案 / 待授权 / 待执行」口径；**不宣称已完成发版**。
> **执行边界（严格模式）**：本轮只出方案，不执行任何 git 写操作（commit / push / tag / reset / checkout）、不运行 `bump_version.py <version>` 的 bump 模式、不改 `.env`、不改密码、不部署、不重启、不补数、不连生产机。上述动作如需执行，须由主理人/大师另行授权并亲自操作。
> **采用 Skill（route_id）**：主用 `iteration.version_planning`（版本规划）、`iteration.release_notes`（版本发布说明）、`deployment_ops.rollback_plan`（回滚方案）；辅助 `deployment_ops.gray_release`（观察窗口/回滚触发）、`deployment_ops.production_monitoring`（监控告警阈值）。上述五条 route_id 默认执行模式均为 `strict`、风险等级 `high`，与本次严格模式一致。
> **依据索引**：`references/routing/SKILLS_INDEX.md` 与 `references/library/skills/{10_deployment_ops,11_iteration}/` 下对应 `SKILL.md`。

---

## 1. 发布对象与口径

| 项 | 内容 |
|---|---|
| 发版号（推荐口径，大师「继续」采纳） | **v7.57.0** |
| 覆盖范围 | **一次发版覆盖规划 v7.50–v7.57 共 8 个中版本**（沿用人上一轮 v7.49.0 覆盖 7.42–7.49 的先例） |
| 基线版本 | `APP_VERSION = 7.49.0`（单一来源 `backend/main_new.py`），tag `v7.49.0`，提交 `1e910116fab61182b95d219af374c7d52755f7fb` |
| 当前回滚锚点 | **commit `1e910116` / tag `v7.49.0`**（annotated tag 对象 `6de11866`，指向 `1e910116`）；ops 运行仓 HEAD `1e910116`、工作区干净（0 项变更）、APP_VERSION 7.49.0 |
| dev 工作区 | HEAD `f01f75f5`；125 项变更（含 dist 产物，`frontend/dist/index.html` 引用 `assets/index--nzKIPnU.js`，产物存在、无缺失）。注：本轮只读快照因 pycache 等易变文件在 120–126 间波动，以主理人复核的 125 为准 |
| 版本授权铁律 | v7.50–v7.57 均为**规划标号**，在 bump 与 tag 落地前不等于发版承诺；学徒不擅自 bump / 打 tag / 发镜像 |
| 本次本地提交号 | **白名单登记 `78d1a6de`（独立提交，守 FR-752-A04）+ 实现/测试/文档 `ee494dfd`** / **bump 提交 B（本笔提交）** —— 回滚锚点仍需大师授权后确定。原合并提交 `0bb4bc64` 因把 allowlist 与模板放同一笔触发 A04 真红，已本地拆分为两笔后重做（未推送） |

### 1.1 证据索引（8 份 ACCEPTANCE + PRD §12）

| 版本 | 验收文档 | 主题 | 关键出口证据 |
|---|---|---|---|
| v7.50 | `docs/ACCEPTANCE-v7.50.md` | 可信度收口 | `test_doc_version_truth.py` 4 passed；请求级 P95 分层 SLO |
| v7.51 | `docs/ACCEPTANCE-v7.51.md` | 性能与等待体验 | overview 单飞 / preview 负缓存 / 三档等待 9 passed |
| v7.52 | `docs/ACCEPTANCE-v7.52.md` | 前端架构护栏 | A01 自动发现 42 组件、A02 分层 7 passed、首屏预算门禁 |
| v7.53 | `docs/ACCEPTANCE-v7.53.md` | 测试可信化 | 增量覆盖率接线 / 报告 metadata / 门禁有效性 19 passed |
| v7.54 | `docs/ACCEPTANCE-v7.54.md` | 体验一致性 | 降级 reason / 四态文案 / 14 主题键盘实测 / 数据新鲜度 |
| v7.55 | `docs/ACCEPTANCE-v7.55.md` | 运维韧性 | `verify_deploy_manifest.py` / `qc-service.sh` 入库 / `OPS-CONSISTENCY-v7.55.md` |
| v7.56 | `docs/ACCEPTANCE-v7.56.md` | AI 降级口径与耗时联动 | `/metrics` 进程内 P95 / 三字段四态 / `test_ai_metrics_756.py` 14 passed |
| v7.57 | `docs/ACCEPTANCE-v7.57.md` | 安全与收官 | 安全 20 passed / 安全三件套 109 passed / `SECURITY-ASSESSMENT-v7.57.md` |

- **PRD §12**（`docs/PRD-7.50-7.57-存量打磨与体验深化.md`）：**33/33 FR 逐条落定，0 条未达成、0 条虚报**；其中 **9 条带「降级 / 待授权 / 待实测」标注**（详见第 6 节）。§12.2 记录 13 条被实测推翻的评估假设；§12.3 记录七道流程文档回写完成。
- **本轮复核测试证据（已核实，主理人提供）**：终局 28 文件回归 **289 passed（122.82s）**；7.57 安全 **20 passed**；安全三件套（S01-R3 补登记）**109 passed**；`bump_version.py --check` **5 类来源一致**；`check-templates.js` **checked=9 failed=0**；首屏 **1,399,973 B / 107 文件（预算 1,400,000，余量 27 B）**；`test_doc_version_truth.py` **4 passed**。

---

## 2. 严格模式下的完整发版时序

> 以下为**建议时序**，全部步骤均为**待执行**。标记「需授权」的步骤，未经大师明确授权不得执行。
> 每一步给出：要做什么 / 验收标准 / 失败处理 / 回滚锚点。

### 步骤 0 — 上线前置检查（本方案已完成的只读核对）

| 项 | 结论 | 阻塞项 |
|---|---|---|
| 安全门禁 | 判据① 达成、判据②「有条件达成」（72 行启动横幅属既有接受）；无阻塞级问题 | 无 |
| 上线验收 | 33/33 FR 落定，289/20/109 passed，模板/版本/首屏门禁通过 | 无 |
| 备份与回滚 | 回滚锚点明确（`1e910116` / `v7.49.0`）；真实回滚演练**未做**（需授权） | 流程性：真实演练待授权，不阻塞方案 |
| 授权状态 | bump / 提交 / tag / push / 部署 / 重启 / 改密 / 补数 / 转阻塞 **均待授权** | **流程阻塞：全部生产动作需大师授权** |

**结论**：技术证据齐备，**无技术阻塞项**；唯一前置是**大师授权**。方案层面建议「条件放行」——授权后方可进入步骤 3 及之后。

### 步骤 1 — 本地提交（待主理人执行，需授权）

- **要做什么**：将 dev 工作区变更（含 8 份 ACCEPTANCE、PRD §12 回写、`tests/test_security_757.py`、dist 产物等）整理为本地提交。主理人计划做**两笔本地提交**（提交 A：功能与文档；提交 B：bump，见步骤 2）。**不 push、不打 tag**。
- **验收标准**：`git status --porcelain` 干净；`git log -2 --oneline` 可见两笔提交；提交号回填到本文档 §1 占位符。
- **失败处理**：提交被 hook 拦截 → 修门禁问题后再提交，不跳过 hook（`--no-verify` 禁用）。
- **回滚锚点**：提交前 HEAD `f01f75f5`；如需撤销本地提交，用 `git reset --soft <提交 A 之前>`（由主理人执行）。

### 步骤 2 — bump 四处来源（待主理人执行，需授权）

- **要做什么**：主理人运行 `python scripts/bump_version.py 7.57.0`（**bump 模式，本轮学徒严禁运行**）。脚本写入**四处版本来源**：
  1. `backend/main_new.py` 的 `APP_VERSION`
  2. `frontend/package.json` 的 `version`
  3. `README.md` 版本历史首行（标 `**当前开发版本**`）
  4. `docs/HANDOVER.md` 顶部「当前状态」行
  - 第 5 类来源为 git 最近 tag，仅作发布时校验项，不由 bump 写入。
- **验收标准**：`bump_version.py --check` 输出 `APP_VERSION=7.57.0 README=7.57.0 HANDOVER=7.57.0 pkg=7.57.0 tag=7.49.0`，并提示「最近 tag v7.49.0 早于 APP_VERSION（开发中）」为**预期**（tag 在步骤 4 才打）。
- **失败处理**：`--check` 报任一类来源不一致 → 停下修复，不得进入 tag 步骤；若 bump 模式未替换成功，检查正则匹配的目标行是否被手工改坏。
- **回滚锚点**：bump 提交 B 之前（即提交 A）；`git show <提交 A>:backend/main_new.py | grep APP_VERSION` 应仍为 7.49.0。

### 步骤 3 — 复核门禁（待执行；以下命令均可直接运行）

> 由主理人在打 tag 前独立复跑一遍，确认 bump 后版本真值与产物一致。

```bash
cd D:/MyCoding/QuantCalendar/quant-calendar-dev

# 3.1 版本真值（5 类来源一致，tag 项预期为 7.49.0）
PYTHONPATH= ./.venv/Scripts/python.exe scripts/bump_version.py --check

# 3.2 终局 28 文件回归（预期 289 passed / 122.82s）
# 文件集 = 24 回归 + security_757 + no_unauthed_sensitive + secret_masking + ai_fallback_633
# 具体文件清单见 docs/ACCEPTANCE-v7.57.md §5；本方案不杜撰逐一文件名，执行时按该节清单展开
# PYTHONPATH= ./.venv/Scripts/python.exe -m pytest <ACCEPTANCE-v7.57.md §5 的 28 个文件> -q

# 3.2b 文档版本真值（预期 4 passed）
PYTHONPATH= ./.venv/Scripts/python.exe -m pytest tests/test_doc_version_truth.py -q

# 3.3 安全三件套（预期 109 passed）
PYTHONPATH= ./.venv/Scripts/python.exe -m pytest \
  tests/test_no_unauthed_sensitive.py tests/test_security_757.py \
  tests/test_secret_masking.py -q

# 3.4 模板编译门禁（预期 checked=9 failed=0）
cd frontend && node scripts/check-templates.js && cd ..

# 3.5 部署清单/HEAD/health 三方只读一致性（本机无部署清单，预期 exit 2 为环境事实）
PYTHONPATH= ./.venv/Scripts/python.exe scripts/verify_deploy_manifest.py \
  --manifest DEPLOY_MANIFEST.json --repo . --health-url http://127.0.0.1:8000/api/health

# 3.6 工作区与提交状态
git status --porcelain && git log -2 --oneline && git rev-parse HEAD
```

- **验收标准**：3.1 五类来源一致（除 tag 早于 APP_VERSION 的预期提示）；3.2/3.3 passed 数与 §1.1 一致；3.4 `failed=0`；3.5 本机 `exit 2` 视为环境事实（非失败）；3.6 工作区干净、提交号已回填。
- **失败处理**：任一门禁红 → 停止发版流程，定位修复后重跑；**不得带红打 tag**。
- **回滚锚点**：提交 B（bump 后）；回退用 `git reset --soft <提交 A>`。
- **说明**：以上命令本轮**未实际执行发版动作**，仅 3.1/3.4/3.5/3.6 的只读部分在本方案编制时做过快照核对；3.2/3.3 的通过数引用主理人已核实证据。

### 步骤 4 — 打 tag 并推送 origin（**需大师另行授权**）

- **要做什么**：在提交 B 上打 annotated tag `v7.57.0`，推送到 origin（GitHub）。
  ```bash
  git tag -a v7.57.0 -m "v7.57.0 存量打磨与体验深化收官 — 覆盖 7.50–7.57" <提交 B>
  git push origin v7.57.0
  git push origin HEAD:master   # 如授权同步分支
  ```
- **验收标准**：`git rev-parse v7.57.0^{commit}` == 提交 B；`bump_version.py --check` 显示 tag=7.57.0 与 APP_VERSION 一致；`git ls-remote --tags origin v7.57.0` 有返回。
- **失败处理**：tag 已存在 → 确认指向正确的是提交 B，不覆盖已发布 tag；push 失败 → 检查远端权限/网络，不重试覆盖。
- **回滚锚点**：tag `v7.49.0` / commit `1e910116`。**tag 一旦推送即视为对外发布，删除远端 tag 需谨慎并评估影响**。

### 步骤 5 — GitHub CI + GHCR 镜像（tag 触发，自动；**需授权步骤 4 后才发生**）

- **要做什么**：push tag `v*` 触发 `.github/workflows/ci.yml` 与 `.github/workflows/docker-publish.yml`（两者均**只在 `push tags: v*` 或 `workflow_dispatch` 触发**，日常迭代由 GitLab CI 承担）。`v7.57.0` patch 位为 0，命中 `endsWith(name, '.0')` 构建门槛 → 产出 GHCR 镜像 `ghcr.io/bangbang8000-cell/quant-calendar:{7.57.0,7.57,v7.57.0,latest}`。
- **⚠️ 不可逆提示**：`docker-publish.yml` 的 `KEEP_VERSIONS: 2` 会在发版后由 `prune-versions` job 按发行版本号裁剪旧镜像（含浮动别名），**历史镜像删除不可逆**；脚本硬保护带 `latest` 的版本。本轮发版后预期保留集约为 `v7.57.0, v7.49.0`（以实际 job 输出为准）。执行前须确认无需回滚到更早镜像。
- **验收标准**：两个 workflow 均 success；GHCR 出现 7.57.0 标签；prune 摘要中 `latest` 未被删除；CI run id **待执行后回填**（本方案不杜撰 run id）。
- **失败处理**：CI 红 → 不继续部署，按失败层（lint/契约/版本/UI/测试）定位；镜像构建失败 → 修 Dockerfile 后 workflow_dispatch 重建。
- **回滚锚点**：GHCR 上一版 `7.49.0` 镜像（若已被 prune 裁剪，则无法从 GHCR 回滚，须改用 bundle/本地制品）。

### 步骤 6 — GitLab CI（日常迭代门禁，自动）

- **要做什么**：tag/分支同步到内网 GitLab 后，GitLab CI 承担日常门禁；上一轮 #466/#467 全绿（`gate:unit` 5466 passed / 覆盖率 78.33%）。本轮以实际 pipeline 号为准。
- **验收标准**：`gate:unit` 等阶段全绿；版本号与 APP_VERSION 一致。
- **失败处理**：GitLab 红而 GitHub 绿 → 按 v7.31.5 教训排查「同一判据双实现漂移」，改单一来源，不擅自改门禁阈值。
- **回滚锚点**：同步骤 4。

### 步骤 7 — 生产 bundle 增量升级与双端冒烟（**需大师授权**）

- **要做什么**：沿用上一轮做法，经 `git bundle` 增量把 ops(8000)/dev(8001) 升级到 `v7.57.0` / commit `<提交 B>`：
  1. **升级前备份**：在部署机写 `DEPLOY_MANIFEST.json`（version / git_commit / git_tag / deployed_at / package_sha256 / backup_dir），并留备份锚点（参照上轮 `pre-20261218-103322-{dev,ops}` 命名）。
  2. 生成并传输 bundle → 部署目录解包 → `server_upgrade.sh <制品> <版本> ops`（脚本自动备份/解包/重启/校验/写清单，版本不符自动回滚）。
  3. 双端冒烟：
     ```bash
     curl -s http://127.0.0.1:8000/api/health   # ops，期望 version=7.57.0 status=ok
     curl -s http://127.0.0.1:8001/api/health   # dev，期望 version=7.57.0 status=ok
     cat ~/dsh-workspace/quant-calendar-ops/DEPLOY_MANIFEST.json
     PYTHONPATH= ./.venv/Scripts/python.exe scripts/verify_deploy_manifest.py \
       --manifest <部署目录>/DEPLOY_MANIFEST.json --repo <部署目录>/app \
       --health-url http://127.0.0.1:8000/api/health   # 期望 exit 0 三者一致
     ```
  - 注意：ops 为覆盖式解包，`.env` 须用 `robocopy /XF .env` 排除，避免 dev 配置覆盖生产（PORT=8000 / DEBUG=False）。
- **验收标准**：双端 health `version=7.57.0 status=ok`；自检 `ok=9 warn=1 fail=0`（沿用上轮口径）；三方一致性校验 exit 0；首屏 ERROR=0；首页注入 `v=7.57.0`。
- **失败处理**：health 异常或版本不符 → `server_upgrade.sh` 自动回滚；否则按第 5 节回滚方案人工回退到 `1e910116` / `7.49.0`。
- **回滚锚点**：**backup `<待回填：本次备份锚点名>`**；版本锚点 `1e910116` / `v7.49.0` / GHCR `7.49.0`。

### 步骤 8 — 观察窗口（待执行；参数建议）

- **要做什么**：升级后保持 ≥24h 观察，重点看告警送达、请求级 P95、错误率、数据新鲜度。
- **观察指标与阈值**（建议值，须由主理人确认）：

| 指标 | 阈值 | 处置 |
|---|---|---|
| `/api/health` 双端可用 | 连续 5 分钟不可达 | 触发回滚评估 |
| HTTP 5xx 错误率 | 连续 10 分钟 > 1% | 查日志；持续则回滚 |
| 请求级 P95（warm） | 关键路径 > 2s 持续 | 查 `[req]` phase 归因；非阻塞观察 |
| 告警送达 `sent` | 首轮 `sent>=1`；通道故障事件 | 按 FR-755-O01 通道故障判定处理 |
| 启动自检 | `fail=0` | 出现 fail 立即排查 |
| 数据新鲜度 | stale 项有责任标签 | 按 FR-750-O02 治理 |

- **失败处理**：命中回滚触发条件 → 进入第 5 节回滚方案。
- **回滚锚点**：同步骤 7。

### 步骤 9 — 失败回滚（预案，待授权/待执行）

见第 5 节。

---

## 3. 环境变量与配置（不含真实密钥）

| 变量 | 用途 | 示例值（脱敏） | 说明 |
|---|---|---|---|
| `APP_VERSION` | 版本单一来源（`backend/main_new.py`） | `7.49.0` → 目标 `7.57.0` | 由 bump 写入，不手改 |
| `KEY_VIEW_PASSWORD` | 「查看完整密钥」口令 | **不配置**（默认哨兵 `admin123` 由 V4.1 兜底拒绝） | 配强口令需大师授权；本轮不动 |
| `PORT` | 服务端口 | ops `8000` / dev `8001` | `.env` 不动 |
| `DEBUG` | 调试开关 | ops `False` / dev `True` | 生产禁 debug |
| `KEEP_VERSIONS` | GHCR 镜像留存 | `2` | 在 `docker-publish.yml`，裁剪不可逆 |

> 本方案**不写入任何真实密钥**，`.env` 全程未改。

---

## 4. 数据库初始化与备份

- 本轮 **33 条 FR 无数据库 migration / 无 schema 变更**（多为门禁、缓存、文案、可观测性、安全评估类改动），故**无新增迁移 SQL、无 rollback SQL 需求**。
- 生产升级仍执行**文件级备份**（bundle 覆盖式解包前的 `backup_dir`），回滚以备份目录 + `DEPLOY_MANIFEST.json` + tag `v7.49.0` 为锚点。
- 如后续授权补数（L01 全市场灌数），另立项并单独备份，不并入本次发版。

---

## 5. 回滚方案（回滚锚点：`1e910116` / tag `v7.49.0`）

> 依据 `deployment_ops.rollback_plan`：上线方案必须同时含回滚方案；涉及数据库变更须说明可逆性——本轮无 DB 变更。

| 对象 | 回滚方式 | 命令/动作（待授权执行） | 风险与验证 |
|---|---|---|---|
| 代码（本地） | 撤销本地提交 | `git reset --soft <提交 A>`（提交 A/B 号待回填） | 保留工作区改动；回退后 `APP_VERSION=7.49.0` |
| 代码（远端） | tag / 分支回退 | 评估后删除错误 tag、把 master 指回 `1e910116` 并强推（**高风险，需大师书面授权**） | 强推影响协作者，谨慎 |
| 部署（生产） | 备份目录覆盖 + 清单回退 | 用步骤 7 的 `backup_dir` 恢复；`qc-service.sh <dev\|ops> restart`；`curl /api/health` 验 `version=7.49.0` | 恢复后跑 `verify_deploy_manifest.py` 验 exit 0 |
| 容器镜像 | 切回上一版镜像 | `docker pull ghcr.io/.../quant-calendar:7.49.0` 并切换；若已被 prune 裁剪则用 bundle 制品 | **不可逆点**：7.49.0 可能在步骤 5 prune 后被删，回滚前须确认保留集 |
| 配置 / `.env` | 备份还原 | 用升级前备份还原 `.env` | 本轮未改 `.env`，通常无需回滚 |
| 第三方依赖 | 锁定版本 | 依赖锁未漂移（`gate-lock-drift.sh`）；如需回退按 `requirements.lock` 重装 | 无新增依赖 |

**回滚演练清单（未执行，需授权）**：
- [ ] 数据库可逆性：本轮无 DB 变更 → 不适用
- [ ] 是否有备份：生产升级前必须写 `DEPLOY_MANIFEST.json` + `backup_dir`
- [ ] 是否有 migration 编号 / rollback 脚本：不适用
- [ ] 是否存在不可逆变更：**GHCR prune 裁剪旧镜像不可逆**；远端强推 tag/分支不可逆
- [ ] 是否演练过回滚：**否**（FR-755-O02 仅做只读一致性校验，真实回滚演练待大师授权）
- [ ] 回滚后如何验证业务恢复：双端 health `version=7.49.0 status=ok` + 自检 `fail=0` + 三方一致性 exit 0

> **诚实标注**：真实回滚演练**未执行**，不生成 `docs/ROLLBACK-DRILL.md`，不宣称演练验收项。上一轮 v6.4 曾用 `scripts/rollback_drill.py` 做过 39.2s/54.5s 恢复演练（预算 300s），本轮未复用。

---

## 6. 本次明确不做事项清单（含授权标注）

| 事项 | 本轮状态 | 是否需授权 | 依据 |
|---|---|---|---|
| 改密 / 配强口令（`KEY_VIEW_PASSWORD` / guest/guest / admin/admin） | **未做** | **必须大师授权** | FR-757-S01；不改密码=当前最安全姿态 |
| 真实回滚演练 | **未做** | **必须大师授权** | FR-755-O02；仅只读一致性校验 |
| 部署 / 重启生产服务 | **未做** | **必须大师授权** | 严格模式红线；本方案只出时序 |
| 补数（L01 全市场灌数 / L02 全量预计算） | **未做** | **必须大师授权 + 另立项** | 上游无 12 月数据，不造数据 |
| 转阻塞开关（e2e T04 / 移动端 U04 / e2e-visual） | **未做（保持 continue-on-error）** | **必须大师授权** | 连续 5 次稳定绿 0/5，不拿 runner 稳定性绑架发布 |
| 改 `.env` / 改密码 / 连生产机 / bump / tag / push | **未做** | **必须主理人/大师授权** | 严格模式授权红线 |
| 删除或修改 `scripts/_dbg3.py` | **未做** | 不授权（本轮不改） | 历史遗留，见第 7 节 |
| R1/R4/R7 等跨文件安全改进（单一来源常量 / 日志注入 / 告警文案） | **未做（仅建议）** | 需授权且涉及他人归属文件 | `SECURITY-ASSESSMENT-v7.57.md` §4 |

---

## 7. 风险与降级清单（是否阻塞发版及理由）

| # | 风险 / 降级项 | 是否阻塞发版 | 理由 |
|---|---|---|---|
| 1 | **首屏余量 27 B**（1,399,973 / 1,400,000；WARN 线 1,395,000 未达） | **不阻塞（但脆弱）** | 预算硬线未破、门禁通过；但后续任何新增首屏静态代码须先分包，否则触线。§12.2 假设 2 已留痕 |
| 2 | **进程内 P95**（FR-756-I01：仅 `/api/ai` 进程内样本，无跨进程抓取） | **不阻塞** | 口径限制已知并如实标注；门禁覆盖真实请求分层 SLO，非虚报达标 |
| 3 | **rerunfailures 降级**（FR-753-T06：插件登记，CI 走降级路径，`RERUN_COUNT=0`，未设惩罚阈值） | **不阻塞** | 仍产出字段对齐的 `flaky-report.json`；非门禁绕过 |
| 4 | **29 条 WARN**（FR-752-A01：setup 暴露面交叉校验首版 WARN，只告警不阻塞） | **不阻塞** | 首版保守发现，未虚报清零；注入违规即红的负向用例已守门 |
| 5 | **R1** 默认弱口令哨兵 `admin123` 两处字面量重复 | **不阻塞** | 两处一致、V4.1 兜底生效；收敛为单一来源属跨文件改进，需授权 |
| 6 | **R4** `target` 日志注入（用户可控字符串，仅 admin 失败路径） | **不阻塞** | 低危；建议白名单校验，需授权 |
| 7 | **R5** 「口令错/目标未知」时延与文案差异可做 oracle | **不阻塞** | 低危，需 admin 令牌且有速率限制（600/min） |
| 8 | **R7** 日志含默认口令字面 72 行（启动自检告警横幅） | **不阻塞** | 判据②为「有条件达成（既有接受）」；7.50 S01 已裁定不动；已加白名单守卫，任何其它日志行打印口令即红 |
| 9 | **e2e 转阻塞未做**（T04/U04 保持 continue-on-error） | **不阻塞** | 环境波动属 runner 稳定性；转阻塞需授权，不绑架发布 |
| 10 | **on-box 实测不可得**（FR-755-O02 用夹具实跑） | **不阻塞（流程性）** | 本机无部署实例；真实一致性以部署机 `verify_deploy_manifest.py` 实测为准 |
| 11 | **生产日志降噪未实测**（FR-755-O03） | **不阻塞** | 代码级降噪已落地，生产 app.log 未复现属实测限制 |
| 12 | **本地 Windows 假红灯 xfail**（FR-753-T05） | **不阻塞** | 仅 Windows 且非 CI 生效 |
| 13 | **`scripts/_dbg3.py` 语法错误**（历史基线提交 `f3d932cc` 带入，第 6 行字符串未闭合） | **不阻塞** | 已跟踪文件，`gate-lint.sh` 只 ruff `backend/`，不进 CI 门禁；本轮未改、不影响发版。**不要修改该文件** |
| 14 | **GHCR prune 裁剪旧镜像**（`KEEP_VERSIONS: 2`） | **不阻塞发版，但影响回滚能力** | 不可逆；发版前确认无需回滚到更早镜像，必要时先留一份镜像备份 |
| 15 | **13 条评估假设被实测推翻**（§12.2） | **不阻塞** | 已逐条修订留痕，非未决问题 |

**总体判断**：**无技术阻塞项**。安全评估「有条件达成」属既有接受，不构成发版阻塞；唯一前置为**大师授权**。

---

## 8. 监控与告警清单（观察窗口）

| 项 | 入口 | 阈值 | 排查路径 |
|---|---|---|---|
| 健康 | `curl /api/health`（ops 8000 / dev 8001） | version 不符 / 连续 5 分钟不可达 | `qc-service.sh <dev\|ops> status` → 日志 |
| 错误率 | `/metrics`、`/api/system/metrics` | 5xx 连续 10 分钟 > 1% | `record_request` 中间件 → app.log |
| 请求耗时 | `[req] phase=queue\|upstream\|compute` | warm P95 > 2s 持续 | `[req]` 阶段归因 → 缓存命中 |
| 告警送达 | 通道故障事件 / `cycle_id` | 首轮 `sent>=1`；3 轮或 24h 零送达判通道故障 | FR-755-O01 事件 |
| 自检 | 启动自检 | `fail=0` | 自检 9 项明细 |
| 数据新鲜度 | `freshness.*.{stale,as_of,reason}` | stale 项无责任标签 | FR-750-O02 责任管道 |
| 部署一致性 | `verify_deploy_manifest.py` | exit≠0 | manifest / HEAD / health 三方 |

---

## 9. 运维手册要点 / 发布说明（内部版）

- **发布说明（用户版，待授权后填充）**：v7.57.0「存量打磨与体验深化」一次覆盖 7.50–7.57：可信度收口、性能与等待体验、前端架构护栏、测试可信化、体验一致性、运维韧性、AI 降级口径、安全与收官。
- **发布说明（内部版）**：33/33 FR 落定、9 条带降级/待授权标注；289/20/109 passed；首屏余量 27 B；GHCR prune 不可逆；真实回滚演练未做。
- **运维手册要点**（`docs/RUNBOOK.md`、`docs/wiki/09-运维与发布.md`）：升级走 `server_upgrade.sh` + `DEPLOY_MANIFEST.json`；回滚以备份目录 + tag `v7.49.0` 为锚点；双端 health/自检冒烟必做。
- **下一步建议**：① 大师授权后由主理人执行步骤 1–2（本地提交 + bump）；② 回填提交号与备份锚点；③ 授权后执行 tag/push/CI/部署；④ 观察窗口通过后出正式发布说明与交付文档沉淀（`iteration.handover_docs`）。
- **需要补充的信息**：大师对「改密 / 真实回滚演练 / 转阻塞开关 / 补数」的授权决定；本次备份锚点命名；CI run id 与 pipeline 号（执行后回填）。

---

## 8 v7.57.1 补丁修订（2026-12-21 · 大师授权口径）

| 项 | 实况 |
|---|---|
| v7.57.0 发布动作 | 已 push origin/gitlab master 与 annotated tag `v7.57.0`（指向 `5dd1a23d`）；远端 tag 对象 `516f4e29…` |
| GitHub CI | run `50737412633` = **failure**。硬失败 `layer1-lint-contract`：`gate-lock-drift.sh` 检出 `+pytest-rerunfailures`（`requirements-dev.in` 已声明、锁文件仅注释占位）；其余 10 个 job 因 `needs` 被 skipped |
| e2e-visual | 15 场景断言失败，但 job 为 `continue-on-error`；`.login-box` / `.qc-sidebar-link` 选择器在 `v7.49.0` 源码同样不存在，属历史过期用例，非本轮回归；`BROWSER_OK=1` 才暴露 |
| Docker/GHCR | run `50737412675` = success，镜像标签 `{7.57.0,7.57,v7.57.0,latest}`，`revision=5dd1a23d`；prune 保留 `v7.57.0`/`v7.49.0`，删除 `v7.39.0`（不可逆），`latest` 未被删 |
| GitLab CI | 无 API 权限，未取到 pipeline 号（如实，不杜撰） |
| 生产 | **未升级**：ops(8000)/dev(8001) 仍 7.49.0 ok；无备份锚点、无新 manifest |
| 大师裁定 | ① 不改写已发布 tag；② 发 **v7.57.1** 补丁重跑 CI/镜像，全绿后再升级生产；③ 撤回未固化的 `pytest-rerunfailures` 声明（与已书面接受的“插件未实装、降级路径”一致） |
| 回滚提示 | 下次 tag 发布再次触发 prune，按 `KEEP_VERSIONS: 2` 推算 `7.49.0` 镜像很可能被删；生产回滚改用升级前备份目录 + bundle 制品，不依赖 GHCR |

> 本节为执行后的事实回写；v7.57.1 的 CI run id、生产备份锚点与双端冒烟结果待执行后由主理人继续回填。

---

## 9 v7.57.2 补丁修订（2026-12-21 · 大师授权口径）

| 项 | 实况 |
|---|---|
| v7.57.1 发布动作 | tag `v7.57.1` 建于 `c430db90`，已推 origin/gitlab；v7.57.0 tag 未删未覆盖 |
| GitHub CI | run `50740066778` = **failure**：锁漂移已修好（gate-lock-drift PASS），但 `layer1-lint-contract` 的 ruff 步骤新暴露 5 处 E702（`backend/api/v1/portfolio.py` 505/548/553/660/665，本轮 7.51 引入，v7.49.0 基线无）；其余 10 job 仍被 `needs` skipped |
| e2e-visual | 仍 15 场景过期选择器失败（`.login-box`/`.qc-sidebar-link`），`continue-on-error`，非本轮回归 |
| GHCR | Docker run `50740066920` success，但 `build-and-push` 因 `endsWith(ref_name,'.0')` 被 skip（patch 版不产镜像，符合既有决策）；仅 prune 运行，保留 `v7.57.0`/`v7.49.0`，删除 0 条，`latest` 仍指 v7.57.0 |
| 生产 | **未升级**：ops(8000)/dev(8001) 仍 7.49.0 ok |
| 大师裁定 | 不改写已发布 tag；发 **v7.57.2** 补丁拆开 E702 并重跑 CI，全绿后再升级生产 |
| 修复与复核 | 提交 `248c5e91`：5 处改为等价元组赋值/表达式，try/finally 语义不变；同文件压缩回 699 行过五维 E1（100.0 PASS）。主理人独立复核：ruff `backend/` 0 error、五维 100.0 PASS、28 文件 289 passed |
| 回滚提示 | 生产回滚仍以升级前备份目录 + bundle 制品为锚点，不依赖 GHCR（patch 版无镜像） |

> 本节为执行后的事实回写；v7.57.2 的 CI run id、生产备份锚点与双端冒烟结果待执行后由主理人继续回填。

---

## 10 v7.57.3 补丁修订（2026-12-21 · 大师授权口径）

| 项 | 实况 |
|---|---|
| v7.57.2 发布动作 | tag `v7.57.2` 建于 `3ecb8594`，已推 origin/gitlab；三个旧 tag 均未删未覆盖 |
| GitHub CI | run `50742834347` = **failure**：layer1-lint-contract ✓ PASS（锁漂移+E702 均修复）、ui-system-gate ✓ PASS；**security ✗ FAIL**（bandit B113 `backend/realtime_quotes.py:384`，Confidence=Low）；e2e-visual 15 场景过期选择器失败（continue-on-error）；其余 8 job 因 security 红被 skipped |
| B113 定性 | bandit 1.9.4 对直接内联的三元 `timeout=timeout if timeout is not None else self._timeout` 误判（`ast.IfExp` 取值失败）；探针验证：先赋 `req_timeout` 再传 → B113 1→0，ruff 全绿、相关用例 5 passed |
| SAST 基线 | **未改**：CI 日志仅报 B113 一条新增，说明 Linux 下 21 条存量基线正常匹配；本地 Windows 反斜杠路径导致全量比对 EXIT=1 属本机假红，重建基线会削弱门禁，故不动 |
| 生产 | **未升级**：ops(8000)/dev(8001) 仍 7.49.0 ok |
| 大师裁定 | 不改写已发布 tag；发 **v7.57.3** 补丁重跑 CI，全绿后再升级生产 |
| 本地预跑（主理人） | 可运行的门禁：gate-ui-system ✓、gate-rbac 35 passed、gate-pit 27 passed、gate-perf 4+14 passed、gate-split-parity 53 passed、gate-bundle ✓、五维 100.0 PASS；本机缺 `detect-secrets-hook`/`pip-audit`/`uv`，相关门禁留 CI 判定；gate-coverage-modules 本机 120s 超时但已见 103 passed / 78.79% |
| 回滚提示 | 生产回滚仍以升级前备份目录 + bundle 制品为锚点，patch 版无 GHCR 镜像 |

> 本节为执行后的事实回写；v7.57.3 的 CI run id、生产备份锚点与双端冒烟结果待执行后由主理人继续回填。

---

## 11 v7.57.4 集中清理版（2026-12-21 · 大师裁定「暂停发版、集中清理后一次发」）

| 项 | 实况 |
|---|---|
| 触发 | CI run 50745804617 的 `gate-unit.sh` 首次真跑全量 5642 用例 → 17 failed / 5625 passed；主理人本地复现 15 项并纠正 ops「历史测试债」定性（多为 7.50–7.57 本轮改动引入） |
| 修复分工 | frontend-engineer 10 项（`--qc-sticky-offset` 令牌、五语别名接线保持 state-copy 单一来源、死键 aria-label、空态/超时文案、themes-pages.css 1200 行）；backend-engineer 2 项（loop_noise 去硬编码 logger 名 + 静默 except 改 DEBUG 留痕）；qa-engineer 5 项（C1 44/44 同源动态断言且保留 anti-fake、五维语义、degradedNotice 登记、CI 无 `.env` 时 skip 但存在时严格扫描、user_manager 测试隔离） |
| 附加闭环 | A04 指纹经主理人授权重建，仅 AiPage/ResearchPage/ShorttermPage/SystemPage 四项漂移，其余 38 项不变；7.56 新增 AI 函数登记进 backend_surfaces golden；dist 重建为 `index-C5L7K6XI.js`，引用完整 |
| 本地假红 | `test_v69x4_ui_fixes` 因 node_modules element-plus 2.14.10 vs lock/vendored 2.14.5 红，CI 按锁装 2.14.5 不红；`test_request_slo_gate` 因开发服务器真实慢请求污染 `logs/app.log` 红，精确移除该行后 12 passed，判据未改 |
| 主理人复核 | 合并 46 个测试文件 **471 passed**（含原 17 项、parity、i18n/state-copy 全量、28 文件跨版本）；ruff backend/ 0 error；五维 100.0 PASS；模板 checked=9 failed=0；版本 5 源一致 |
| 发布计划 | 不再发新补丁试探；以 v7.57.4 打 annotated tag 跑 CI。layer1/UI/security/layer2 及此前 skipped 的 8 个 job 必须全绿（e2e-visual 的 15 个过期选择器 `continue-on-error` 单独记录）后才升级生产 |
| 回滚锚点 | 代码 `1e910116` / tag `v7.49.0`；生产升级前备份目录 + bundle 制品；GHCR 7.49.0 镜像可能被 prune，回滚不依赖镜像 |
| 仍未授权 | 改密/配强口令、真实回滚演练、e2e/mobile 转阻塞、补数、部署后的生产重启观察窗口（本版 CI 全绿后另行授权升级） |

> 本节为执行后的事实回写；v7.57.4 的 CI run id、生产备份锚点与双端冒烟结果待执行后由主理人继续回填。

---

## 12 v7.57.5 发布候选（2026-12-21 · 白屏与 dist 修复后）

| 项 | 实况 |
|---|---|
| v7.57.4 CI run 50761145582 | layer1/ui/security/**layer2（原 17 项全修）**/split-parity/pit/rbac/performance/bundle-size 均 PASS；**唯一硬门 dist-sync-gate FAIL**；mobile-smoke 与 e2e-visual 是 `continue-on-error`，非硬阻塞（ops 已更正口径） |
| 白屏真缺陷 | `frontend/js/app-logic.js` 的 return 引用 `degradedNotice` 但漏从 `__watchlistDomain` 解构 → `createAppLogic` 抛 ReferenceError → 整页空壳；QA/主理人双重复现并验证注入兜底即恢复 |
| 修复 | `app-logic.js` 补解构（仅一行）；`bash scripts/ci/build-frontend.sh` 按锁 `npm ci` 重装 element-plus 2.14.5，两次独立构建哈希一致；index-Ccz98XJY.js，vendor 三件与 CI 一致 |
| 验证 | 浏览器复验：`.qc-mobile-nav`=1、`.qc-mobile-tab`=5、`#app` 非空、pageerror=[]；mobile_smoke M-01 五项全绿；171/175 项相关测试通过（parity/consistency/degraded_copy/state_copy/i18n/doc truth）；模板 9/0；五维 100.0 PASS |
| 非阻塞遗留 | mobile-smoke 剩余 8 项：种子数据缺失（日历池/自选/复盘空库）与 headless 手势派发类；CI job `continue-on-error: true` 且不跑种子数据准备，不伪造绿灯；建议另立测试基建任务补种子数据与手势可靠性 |
| 发布条件 | 以 v7.57.5 打 tag 跑 CI；硬门（layer1/ui/security/layer2/dist-sync 及 8 个非 continue-on-error job）必须全绿才升级生产 |
| 回滚锚点 | 代码 `1e910116` / tag `v7.49.0`；生产升级前备份目录 + bundle 制品；GHCR 回滚不依赖镜像（patch 版无镜像） |

**执行后回填（主理人独立验证，2026-12-21）**：

| 项 | 实测值 |
|---|---|
| tag / commit | `v7.57.5` → `3aab567f3b2d497ecff014f4e053dd584f9de609`（远端 tag 对象 `1d992965…`），origin/gitlab 均已推送，旧五个 tag 未删未覆盖 |
| GitHub CI | run `50766791463` = **success**：layer1 15s / ui-system 8s / security 59s / layer2 9m9s / dist-sync 25s / rbac 55s / performance 49s / pit 43s / bundle-size 26s / split-parity 52s / e2e-visual 5m56s 全绿；`mobile-smoke` FAIL 但 `continue-on-error`，非阻塞（空库/headless 手势 8 项） |
| Docker | run `50766791517` success；patch `.5` 按设计 SKIPPED build-and-push，仅 prune，保留 `v7.57.0`/`v7.49.0`，删除 0 条 |
| 制品 | 本地/远端 sha256 `e970897dcfb56f06969a55bd80f41f98481b7e08053cdc14075f4e012ac04921`（129M），凭据文件 grep 为空 |
| 生产升级 | ops(8000) 7.49.0→7.57.5，备份 `pre-20261221-172515-ops`（964M）；dev(8001) 7.49.0→7.57.5，备份 `pre-20261221-172547-dev`（514M） |
| 双端冒烟 | 8000/8001 均 `version=7.57.5 status=ok`、self_check `healthy=true ok=9 warn=1 fail=0`；manifest version/git_commit/git_tag 一致；首页注入 `v=7.57.5` |
| 未做 | 改密、配强口令、补数、真实回滚演练、容器镜像发布（patch 版）、GitLab pipeline 号（API 无权限，未杜撰） |

---

> **免责声明**：本文件为方案文档，所有「待执行」步骤均未实施。文中提交号、CI run id、备份锚点凡未填具体值处均为占位符，执行后由主理人回填；本方案不杜撰任何提交号或 run id。
