# 五维质量护栏复检报告 (v7.57.2)

- 综合得分: **100.0 / 100**
- 结论: **PASS**（FAIL 0 项，WARN 0 项）
- 生成方式: `python3 scripts/five_dim_audit.py`（静态审计，幂等可复跑）

## 维度得分

| 维度 | 名称 | 得分 | 检查项 |
|---|---|---|---|
| A | 美观 | 100.0 | 3 |
| C | 便捷 | 100.0 | 2 |
| E | 高效 | 100.0 | 2 |
| L | 逻辑清晰 | 100.0 | 2 |
| O | 方便运维 | 100.0 | 2 |

## 检查明细

| 编号 | 检查项 | 结果 | 说明 |
|---|---|---|---|
| A1 | 设计令牌覆盖率 | ✅ pass | var(--*) 9827 处 / 裸色值 459 处, 令牌化率 95.5% |
| A2 | 明暗主题完整性 | ✅ pass | light=✓ dark=✓ |
| A3 | 前端产物体积 | ✅ pass | 最大文件 vendor-ep-D_Z8Oy6c.js 916KB (上限 1464KB) |
| C1 | 新功能前端可达性 | ✅ pass | 前端已接入 44/44 个自动发现域 [AI 评估←/api/ai/auto-config(前缀); 预警规则←/api/alerts/channels(前缀); 页面热度←/api/analytics/event(前缀); 审计←/api/audit/logs(前缀); 用户认证←/api/users(前缀); 策略回测←/api/backtest(前缀); 备份←/api/backup/create(前缀); 策略日历←/api/calendar(前缀); ai-chat←/api/ai/chat(前缀); 仪表盘←/api/dates(前缀); 数据字典←/api/data-dict(前缀); 数据刷新←/api/data-refresh/config(前缀); dwh←/api/dwh/refresh(前缀); 执行与实盘联动←/api/execution/plans(前缀); 反馈←/api/feedback(前缀); 飞书推送←/api/feishu/config(前缀); 重点跟踪←/api/focus/history(前缀); 信号框架←/api/market/datasource/config(前缀); 数据新鲜度←/api/meta/freshness(前缀); 用户组管理←/api/groups(前缀); 任务队列←/api/jobs(前缀); 市场行情←/api/market/datasource/config(前缀); market-fuyao←/api/market/datasource/config(前缀); 策略市场←/api/marketplace/items(前缀); 开放 API←/api/openapi(前缀); 参数治理←/api/strategies(前缀); 形态匹配实验室←/api/pattern/candidates(前缀); K线形态←/api/market/datasource/config(前缀); 组合持仓←/api/portfolio(前缀); 可靠性←/api/reliability/freshness(前缀); 报表中心←/api/reports/export(前缀); research←/api/research/attention-resonance(前缀); 搜索←/api/search(前缀); 初始化向导←/api/setup/complete(前缀); 短线复盘←/api/shortterm/anomaly(前缀); shortterm-extras←/api/shortterm/anomaly(前缀); 分析报告←/api/reports/export(前缀); 策略执行←/api/strategies(前缀); 策略研究←/api/strategies(前缀); 五维评分←/api/strategies/scores/auto(前缀); 系统监控←/api/system/execution-history(前缀); 择时研究←/api/timing/efficacy(前缀); 多视图聚合←/api/view(前缀); 自选股←/api/watchlist(前缀)]; 待接入(已登记排除): 协作、数据导出导入、数据血缘、盘中实时报价、数据质量、RBAC 权限、研究模式、FILE:router、强度与拐点、用户配置、v3 评估历史、v3 协作组、API v3、v3 自选股 |
| C2 | 端点说明覆盖率 | ✅ pass | 358/424 个端点带说明(docstring) |
| E1 | 模块体积 | ✅ pass | 无未登记超限模块 |
| E2 | 索引覆盖 | ✅ pass | 迁移内 CREATE INDEX 18 条 |
| L1 | 路由重复 | ✅ pass | 共 418 条路由, 无重复 |
| L2 | 迁移连续性 | ✅ pass | 13 个迁移, 最新 13, 无缺号 |
| O1 | 版本三处对齐 | ✅ pass |   ✓ 5 类来源一致 (tag 为发布时校验项) |
| O2 | 启动自检项 | ✅ pass | 自检函数 10 个 |

## 结论与后续

五维护栏全部检查项无 FAIL；WARN 项已登记为后续收口项（不阻断发布）。
