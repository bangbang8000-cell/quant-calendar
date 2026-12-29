#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
量化选股日历 - FastAPI 后端服务
重构版：模块化路由架构
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from paths import FRONTEND_DIR, INDEX_HTML_FILE, MANIFEST_JSON_FILE, SW_JS_FILE
from auth import get_admin_user

from fastapi import FastAPI, Depends, Request, HTTPException as _HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse as _JSONResponse
from contextlib import asynccontextmanager
import logging
import secrets

from config import settings
from rate_limit import setup_rate_limiter
from api.v1.router import api_router
from api.v1.errors import register_error_handlers
import job_tasks  # noqa: F401  # V5.0.7 T-5.0.73: 批量任务注册到任务队列
import research_jobs  # noqa: F401  # v7.29: 策略研究任务 (独立子进程执行) 注册到任务队列
import rbac  # noqa: F401  # V5.0.8 T-5.0.81: RBAC 2.0 权限引擎
import metrics  # noqa: F401  # V5.0.9 T-5.0.96: 观测性 (uptime/SLO)
import structured_log  # noqa: F401  # V5.0.9 T-5.0.96: 结构化日志

# 配置日志 (v3.4.0-T6: 按日轮转 + 保留 30 天)
import os
from logging.handlers import TimedRotatingFileHandler

LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logs")
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        TimedRotatingFileHandler(
            os.path.join(LOG_DIR, "app.log"),
            when="midnight",
            backupCount=30,
            encoding="utf-8",
        ),
    ]
)
logger = logging.getLogger(__name__)

# V5.0.9 T-5.0.96: 结构化日志 — 追加 JSON 文件 handler (app.json.log, 按日轮转保留 30 份)
# 6.3.2 (T-6.3.2.4): 复核应用日志轮转 — basicConfig(app.log) + JSON handler(app.json.log)
# 均按日轮转; 重复启动不重复安装 (handler 幂等去重见 structured_log.install_json_handler)
try:
    structured_log.install_json_handler(LOG_DIR)
except Exception as e:
    logger.warning("结构化日志 handler 安装失败 (忽略): %s", e)

# ===== 应用生命周期管理 (v1.10: lifespan 替代 on_event) =====
@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动/关闭生命周期"""
    # v3.3.0-T9: 启动 schema 校验 (损坏自动告警而非静默)
    # v3.7.3: DB 初始化失败时拒绝启动，避免在损坏数据上运行
    import db
    # v3.14.2: 增量迁移 (watchlist 增加 name 列)
    try:
        db.migrate()
    except Exception as e:
        logger.warning(f"DB 增量迁移失败(可忽略): {e}")
    # V5.0.9 (T-5.0.94): 版本化迁移 — 失败拒绝启动 (schema 不一致/迁移损坏不放行)
    try:
        db.apply_migrations()
        db.validate_migrations()
    except Exception as e:
        logger.critical(f"❌ 版本化迁移失败/校验不通过, 拒绝启动: {e}")
        import sys
        sys.exit(1)
    if not db.schema_ok():
        ok = db.init_db()
        if not ok:
            logger.critical("❌ 数据库初始化/校验失败, 数据可能损坏! 请检查 data/app.db")
            import sys
            sys.exit(1)
        else:
            logger.info("✅ 数据库 schema 已重建")
    else:
        logger.info("✅ 数据库 schema 校验通过")
    # V5.0.9 (T-5.0.96): 观测性 — uptime 基准 + 结构化启动事件 (ok=ok 重复块已删除, 防 UnboundLocalError)
    metrics.record_start()
    structured_log.log_event(logger, logging.INFO, "app_startup",
                             ok=db.schema_ok(), version=APP_VERSION)
    # v7.3.2: 研究接口后台预热（回测实验室首次计算 10s → 用户点进来即命中缓存）
    try:
        import warmup
        warmup.start_background()
    except Exception as _e:  # noqa: BLE001 — 预热失败不影响启动
        logger.info(f"[warmup] 未启动: {_e}")
    # V4.1 (FR-4.1.9): 启动自检 — 默认口令告警 (强烈建议立即轮换)
    # v6.4 (FR-6.4.6): 文案只输出**实际命中**的口令，不再硬编码候选清单
    try:
        from user_manager import user_manager as _um
        for _uname in ("admin", "guest"):
            _msg = _um.default_password_warning(_uname)
            if _msg:
                logger.warning(_msg)
    except Exception as e:
        # 可降级: 启动自检失败不阻断启动, 但需留痕
        logger.warning("启动口令自检失败: %s", e)
    from scheduler import scheduler
    # v7.27 (FR-3): 启动时确保当前年 + 下一年交易日历缓存就绪(跨年前自动预取);
    # 失败/降级不阻断启动, 健康页可见来源与降级状态。
    try:
        import asyncio as _asyncio
        import trading_calendar as _tc
        _cal = await _asyncio.to_thread(_tc.ensure_years)
        logger.info("📅 交易日历预取: %s", _cal)
    except Exception as _e:  # noqa: BLE001 — 日历不可用不阻断启动(降级由 is_trade_day 处理)
        logger.warning("交易日历预取失败(降级运行): %s", _e)
    await scheduler.start()
    logger.info("⏰ 定时任务调度器已启动")
    # V4.0 M4-4: 插件机制 — 启动时加载 backend/plugins/ (失败不阻塞)
    try:
        from plugins import load_plugins
        load_plugins({"app": app})
    except Exception as e:
        logger.warning("插件加载异常(不影响主程序): %s", e)
    # V5.0.3 T-5.0.35: 风险预警 provider 注册到事件总线 (V5.0.4 通知消费; 幂等)
    try:
        from risk_events import register_risk_provider
        register_risk_provider("default")
        logger.info("✅ 风险事件源已注册到事件总线")
    except Exception as e:
        logger.warning("风险事件源注册失败(不影响主程序): %s", e)
    logger.info("🚀 量化选股日历服务启动完成")
    # V5.0 T-5.0.3: 启动自检 (依赖/目录/DB/配置) → 持久化报告 + 摘要日志 (失败不阻塞启动)
    try:
        from reliability import checks
        _report = checks.run_checks(app_version=APP_VERSION)
        logger.info("%s: ok=%s warn=%s fail=%s",
                    "✅ 启动自检通过" if _report["healthy"] else "⚠️ 启动自检有告警/失败",
                    _report["ok_count"], _report["warn_count"], _report["fail_count"])
    except Exception as _e:
        logger.warning("启动自检执行失败: %s", _e)
    yield
    await scheduler.stop()
    logger.info("⏰ 定时任务调度器已停止")

# 应用版本单一来源（与发布版本保持一致，用于健康检查与 OpenAPI 元数据）
# v3.17 全版（3.17.0→3.17.3）交付后定版为 3.17.3; 3.17.4: 前端静态资源缓存爆破; 3.17.5: 数据源延迟趋势+数据健康度移入用量统计
# 3.17.6: K线tab切换修复 + 用量统计增强(结构修复/AI用量可视化/30s自动刷新/热度top10+天数切换/任务失败详情/立即备份)
# 3.17.7: K线tab切换彻底修复 — renderKlineTo 检测容器DOM变化重建实例(getDom) + loadStockKline 恢复先置loaded(容器v-if依赖)
# V6.3 (PRD-6.3): 保留本地版本号 6.3.0 — 导航形态配置化(subnav/tree/toptab) + 顶部栏容器化 + 页签圆角矩形化 + 评估分析命名修复
APP_VERSION = "7.58.2"  # v7.31.3: 两项体验需求 — ①「7 天免登录」: 新增 REMEMBER_TOKEN_EXPIRE_MINUTES=10080, login_user 按 remember 签发 7 天/24 小时, 只延长令牌不保存口令(自动填充交浏览器密码管理器); 登录页勾选默认开(五语); 存 quant_token_expires_at + core.isSessionExpired 启动先判过期, 避免先闪再被 401 踢出. ②股票列表密度: 进出池徽标从名称行移出, 与「N 策略」在策略区左侧纵向两行(宽仍 badge-w, 不占策略网格), 名称独占信息列不再被截断; 行高与密度令牌未动, 虚拟滚动不受影响. 回归 239 passed; v7.31.2: 补齐 v7.31 被 CI layer2 打回的 16 项结构门禁 — 真缺陷 3 项: ①qcState 未暴露 credibilityAudit* 致研究页审计面板静默不渲染 ②variant="textual" 契约样式未实现致文本型指标字号降档丢失 ③.qc-audit 无基类+模板用了不存在的 mt-12; 口径过时 3 项: 进度条改 qc-task-progress/表格改 qc-data-table 的 :rows/页头改 qc-page-shell; 登记 4 项: backtest.py 798 行与 factor_ic.py 707 行登记 v7.32-T1 待拆/静默 except 写原因/qcState 键数 578→582/组件指纹基准重建; 另抽 scripts/module_size_allowlist.py 为单一来源消除「测试绿五维红」双源; 本地 405 项通过; v7.31.1: 依赖锁刷新 — 修复 v7.31.0 打 tag 后 CI「锁文件未漂移」门禁红 (根因: requirements.in 的 fastapi>=0.100.0 无上界, 锁文件为快照, 上游 patch 发版即不一致; 非代码缺陷). 刷新 fastapi 0.165.1→0.165.2 / opentelemetry-api 1.45.3→1.46.1 / filelock 4.3.2→4.3.3, 新版本本地回归 41 项通过; v7.31.0: 可信度重建·视觉体系落地·研究工作台 (A线11条计算口径修复: 参数敏感性改真实重跑/分层回测改等权期序列+Spearman/多窗口收益改shift(-N)/基准首项与复利年化/停牌ST真实字段+覆盖率/成本模型贯穿/日期bisect回显/Sharpe-Sortino-盈亏比-换手统一/IC四位数+Newey-West+FDR/幸存者覆盖率0.1434%披露/引擎与口径版本双轨; B线: 7契约组件7-7接入·手写stat-card 69→0·双轨research-dark-light·图表色值零非兜底硬编码·运行时模板编译门禁39个·16张视觉基线·指标分层; C线: DSR/PBO-CSCV/Bootstrap审计API+前端面板·可用-观察-不可用-不足以判定结论句·研究域6成员锁定·官方种子幂等; 未完成: B7设置页分区重构·C6记录详情结构化 → 7.32.0); v7.30.2: 股票列表状态徽标统一(新入池/已出池)并消除重复/溢出; v7.30.1: 旧格式目录按生效日映射/冻结集合优先; v7.30: 日历持仓口径与入池计算修复 — 目标日单行落盘/空结果/冻结集合/日周四集合/周期全量差集/调度校验/日历降级; 原注释: v7.22: UI 细节修复 — 股票行字号/2×2矩阵居中、问股历史归属与管理员全量视图、回测对比卡片化、研究历史中文名、健康摘要垂直居中; 原注释: v7.21: 择时矩阵单元格统一「动作·强度档」单标签 + 同源图例; v7.20: 择时信号字典 — 买入/卖出/持有/加仓/减仓明确文字, 策略判断与文案同源; 原注释: v7.19: 结构收口与体验优化 — v7.18 按域懒加载(system/ai/research/shortterm 四 chunk)/骨架屏/涨停池分页/个股行统一; v7.19 建仓模块 portfolio_plan/美林时钟四象限与数据新鲜度/虚拟滚动行距/回测默认18个月·100万/短线错误分级/术语中文映射; 原注释: v7.16: 数据可信度与估值透明 — FR-1 OHLC契约(修6+模块)/FR-2 0持仓记失败/FR-3 继承日口径/FR-4 名称+截断/FR-5 信号时间戳/FR-6 统一+08:00/FR-7 freshness合口径/FR-8 可信度闸门/FR-9 日历新增信号分区/FR-10 normalize统一/FR-11 缓存血缘/FR-12 边界保护; 原注释: v7.14: 策略研究模块改进 — FR-1 动态研究窗口(删6处硬编码日期)/FR-2 运行异步化+失败落库/FR-3 降级持久警示条/FR-4 因子IC时序图+分层柱状图/FR-5 扫描模板/FR-6 页内锚点导航/FR-7 运行记录明细展开/FR-8 回测策略动态下拉(sid后缀)+伪回测警示/FR-9 研究历史页+概览入口/FR-10 参数表单双列; 原注释: 6.6.0: 五项用户反馈修复 + 全面优化评估落地 — P0-1a/1b 自选列表不渲染(模板方法未接线即整块静默消失/实时状态四态文案) + 一级菜单「策略」更名「策略概览」 + 美林时钟宏观数据抓取四类根因修复(列名漂移/降序取错/写0覆盖/函数名变更) 与零删除数据订正归档 + 市值单位与日/周/月/季/年多周期涨跌幅(指数成交额 10 倍虚高修复 amount 千元→亿元 /1e5) + Element Plus el-radio label→value 迁移 21 处; 6.5.8: 视觉原子层批次C — 字体栈固定中文回退序(Inter 自托管 + PingFang SC→Microsoft YaHei→Noto Sans SC, 移除 SF Pro Display/Hiragino)/字号阶梯收敛 6 档 12·14·16·18·22·28(旧名保留别名, 删 lg2, icon 改名 --qc-icon-size)/新增排版角色层 5 令牌/卡片标题 18px·500 用尺寸建层级; 6.5.7: 批次B — 主按钮单一 soft 体系(删 7 个死令牌, 实心组收敛 --primary-solid, themes.css 9 处 !important 双源删除)/按钮尺寸归一(height/字号/圆角)/暗色实底去高亮(h,85,65→h,45,39)/玻璃 0.82→0.90; 6.5.6: 视觉原子层批次A — 面层级阶梯(画布↔卡片 1.04→1.21, 凸起 1.10→1.20)/容器描边按色相求解(1.90→2.87 亮, 2.14→3.0 暗)/暗色海军蓝残留清理(4 令牌改运行期提供, 文字导航统一暖中性族)/品牌文字与焦点环按新画布重解; 6.4.0: 可用性与信任收口 — 研究概览加载态(序号按加载器隔离)/二级页签溢出控件激活/详情头去实心渐变/数据新鲜度双向判定+基准自检/陈旧横幅与WS降级细条/弱口令告警回传真实值/lock 依赖门禁; 6.3.6: 密钥与离线缓存安全加固(tushare/config 明文 token 改掩码 + SW API 缓存按身份分区/敏感端点不入缓存 + /api/* no-store); 6.3.5: 密钥查看/编辑不可点击修复(解锁按钮/眼睛移出禁用输入框 #suffix + AI 密钥框取值补 _revealed); 6.3.4: 修复所有 el-select 闭合状态选中文字不可见(selection overflow:hidden 裁剪 EP 绝对定位 placeholder); 6.3.1: 交互一致性批次(原生弹窗清零/长列表虚拟滚动覆盖/四态一致 加载-空-错误统一状态面板 + 模板编译门禁); 承 6.3.0 结构分治基座与 6.1.0 版本编号单一来源口径(APP_VERSION/tag/README/HANDOVER)
# V5.17.3: 全站文字/字体/字号/颜色优化 — 亮暗两套对比度达标 + 字号层级提升 + EP字体统一

# 创建 FastAPI 应用
# v3.17.15 (FR-3.17.15): Swagger 开关 — OPENAPI_ENABLED=false 时 /docs /redoc /openapi.json 一律 404
_docs_url = "/docs" if settings.OPENAPI_ENABLED else None
app = FastAPI(
    title=f"量化选股日历 API v{APP_VERSION}",
    version=APP_VERSION,
    description="基于美林时钟的量化选股系统",
    docs_url=_docs_url,
    redoc_url="/redoc" if settings.OPENAPI_ENABLED else None,
    openapi_url="/openapi.json" if settings.OPENAPI_ENABLED else None,
    lifespan=lifespan,
)

# v3.3.0-T13: 统一错误码体系
register_error_handlers(app)

# V4.1 (FR-4.1.11): 5xx 不回显内部 detail — 统一收敛, 防止内部异常路径泄露

@app.exception_handler(_HTTPException)
async def _converge_http_exception(request, exc: _HTTPException):
    """覆写 5xx HTTPException: 内部 detail 不回显; 其余(4xx)保持默认语义"""
    if exc.status_code >= 500:
        return _JSONResponse(status_code=exc.status_code, content={"detail": "服务器内部错误"})
    return _JSONResponse(status_code=exc.status_code, content={"detail": exc.detail},
                         headers=getattr(exc, "headers", None))

# CORS 安全配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=600,
)
logger.info(f"✅ CORS 配置已加载，允许的源: {settings.cors_origin_list}")

# v3.21 (P1-1): GZip 压缩 — 大 JSON API 响应/静态 JS 传输体积降 60%+ (min_size=1KB)
try:
    from fastapi.middleware.gzip import GZipMiddleware
    app.add_middleware(GZipMiddleware, minimum_size=1024)
    logger.info("✅ GZip 中间件已启用 (min_size=1024B)")
except Exception as e:
    logger.warning(f"⚠️ GZip 中间件启用失败: {e}")

# v1.10: 安全响应头中间件
@app.middleware("http")
async def security_headers(request: Request, call_next):
    # v3.4.0-T3: 结构化请求日志 (trace_id + 耗时)
    import time
    import uuid
    trace_id = request.headers.get("X-Trace-ID") or uuid.uuid4().hex[:12]
    start = time.time()
    # v3.9.5: 在路由处理前生成 CSP nonce (注入到 HTML)
    request.state.csp_nonce = secrets.token_hex(16)
    response = await call_next(request)
    elapsed_ms = (time.time() - start) * 1000
    # v3.4.0-T4: 记录请求指标
    try:
        from api.v1.system import record_request
        record_request(response.status_code, elapsed_ms)
    except Exception:
        logging.getLogger(__name__).warning("操作异常 (v3.4.0-T8)")
        pass
    # v3.17.12 (FR-3.17.12): Prometheus 指标埋点 (method/path/status/延迟)
    try:
        from metrics import record_request as record_prometheus_request
        record_prometheus_request(request.method, request.url.path, response.status_code, elapsed_ms)
    except Exception:
        logging.getLogger(__name__).warning("操作异常 (v3.4.0-T8)")
        pass
    # 排除静态资源和健康检查噪音
    path = request.url.path
    if not path.startswith("/static/") and path != "/api/health":
        # v7.51 FR-751-E03: 阶段归因（phase=queue|upstream|compute）+ 缓存命中。
        # trace 保留；请求参数一律不落盘（本行只含 method/path/status/time/phase/cache_hit/ip）。
        # 端点未显式标注时 compute/cache_hit=0 —— 9s 纯本地读据此定位为"非上游/非排队"。
        logger.info(
            f"[req] trace={trace_id} method={request.method} path={path} "
            f"status={response.status_code} time={elapsed_ms:.0f}ms "
            f"phase={getattr(request.state, 'phase', 'compute')} "
            f"cache_hit={getattr(request.state, 'cache_hit', 0)} "
            f"ip={request.client.host if request.client else '-'}"
        )
    response.headers["X-Trace-ID"] = trace_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    # v3.7.8: 静态资源缓存头 (CSS/JS 长期, 其他短期)
    if path.startswith("/static/"):
        ext = path.rsplit('.', 1)[-1] if '.' in path else ''
        if ext in ('css', 'js'):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        elif ext in ('woff2', 'woff', 'ttf', 'svg', 'png', 'ico'):
            response.headers["Cache-Control"] = "public, max-age=604800"
        else:
            response.headers["Cache-Control"] = "no-cache"
    # v7.18 (FR-801): 构建产物 /assets/* 文件名含内容 hash, 可安全长缓存 + immutable。
    # 原实现未设该头 → 每次导航对 6~8 个 chunk 发条件请求(304), 多出 6~8 个 RTT;
    # 移动端高延迟下这部分纯属浪费(字节数为 0, 时间不为 0)。
    # 仅对 200 生效: 404 一旦被 immutable 缓存, 该 URL 在一年内无法自愈。
    if path.startswith("/assets/") and response.status_code == 200:
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    # V6.3.6 (安全): API 响应一律 no-store — 带凭据的 GET 不得进浏览器 HTTP 缓存
    # (该头只约束浏览器 HTTP 缓存; SW 的 Cache API 不受其影响, SW 侧另有按身份分区策略)
    elif path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    # v3.9.5: CSP nonce 改造 — 用 per-request nonce 替代 'unsafe-inline'
    nonce = request.state.csp_nonce
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        f"script-src 'self' 'nonce-{nonce}' 'unsafe-eval' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "img-src 'self' data: https:; "
        "connect-src 'self' https: ws: wss:; " \
        "font-src 'self' https://cdn.jsdelivr.net; "
        "frame-ancestors 'none'"
    )
    return response

# 启用速率限制
setup_rate_limiter(app)

# 挂载静态文件
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
# V4.3 (方案A): 构建产物 assets (dist/assets → /assets)
_DIST_ASSETS = os.path.join(FRONTEND_DIR, "dist", "assets")
if os.path.isdir(_DIST_ASSETS):
    app.mount("/assets", StaticFiles(directory=_DIST_ASSETS), name="assets")

# V5.0.10-dev(临时验证): 源码零构建入口路由 — /src/main.js (index.html 引用) + /js/* (import 相对路径)
_src_dir = os.path.join(FRONTEND_DIR, "src")
if os.path.isdir(_src_dir):
    app.mount("/src", StaticFiles(directory=_src_dir), name="src")
_js_dir = os.path.join(FRONTEND_DIR, "js")
if os.path.isdir(_js_dir):
    app.mount("/js", StaticFiles(directory=_js_dir), name="js")

# 注册 API v1 路由
app.include_router(api_router)


@app.get("/manifest.json")
async def get_manifest():
    """PWA manifest 配置文件"""
    from fastapi.responses import FileResponse
    return FileResponse(MANIFEST_JSON_FILE)


@app.get("/sw.js")
async def get_service_worker():
    """PWA Service Worker

    v3.17.8 (FR-3.17.8): 注入 APP_VERSION（与 /api/health 版本同源），
    cacheName 含版本 → 发布新版本即缓存爆破。Cache-Control: no-cache
    保证 SW 每次更新时都取到最新版本脚本。"""
    from fastapi.responses import Response
    try:
        with open(SW_JS_FILE, "r", encoding="utf-8") as f:
            sw = f.read()
    except OSError:
        return Response(content="// sw.js not found", media_type="application/javascript")
    sw = sw.replace("__APP_VERSION__", APP_VERSION)
    return Response(
        content=sw,
        media_type="application/javascript",
        headers={"Cache-Control": "no-cache"},
    )


# v3.7.9: index.html 内存缓存 (避免每次请求读磁盘)
_index_html_cache: str = ""
_index_html_mtime: float = 0.0


@app.get("/")
async def root(request: Request):
    """首页 — v3.9.5: 注入 CSP nonce"""
    global _index_html_cache, _index_html_mtime
    try:
        mtime = os.path.getmtime(INDEX_HTML_FILE)
        if mtime != _index_html_mtime:
            with open(INDEX_HTML_FILE, "r", encoding="utf-8") as f:
                _index_html_cache = f.read()
            _index_html_mtime = mtime
    except OSError as e:
        # 可降级: 首页模板不可读时沿用上次缓存, 首次读取失败则为空页面
        logger.warning("首页模板读取失败, 沿用缓存: %s", e)
    # v3.10 (FR-3.10.5): 注入 APP_VERSION（前端资源缓存号联动）+ per-request CSP nonce
    nonce = getattr(request.state, 'csp_nonce', None)
    html = _index_html_cache
    if html:
        html = html.replace('{{APP_VERSION}}', APP_VERSION)
        if nonce:
            html = html.replace('{{NONCE}}', nonce)
    # v7.18 (FR-801): 首页缓存策略显式化 —— 原实现无任何 Cache-Control,
    # 浏览器走启发式缓存, 发布后可能长期复用旧 HTML (引用已删除的 hash 资源 → 白屏)。
    # 这里必须 no-store 而非 no-cache+ETag: HTML 内含 per-request CSP nonce,
    # 一旦 304 复用缓存副本, 内联脚本的 nonce 与本次 CSP 头不匹配 → 内联脚本被 CSP 拦截。
    # no-store 的代价仅为每次导航重下 ~21KB(已 gzip 至 ~6KB), 远小于白屏风险。
    return HTMLResponse(
        content=html,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "Pragma": "no-cache",
        },
    )


@app.get("/api/health")
async def health_check():
    """健康检查 (6.4.1 FR-643b: version/uptime/新鲜度/上次刷新/自检摘要)

    任一指标取不到时降级为 null, 保证健康检查永不 500。
    """
    payload = {
        "status": "ok",
        "version": APP_VERSION,
        "message": "量化选股日历服务运行中",
    }
    try:
        import metrics
        payload["uptime_seconds"] = round(metrics.uptime_seconds(), 1)
    except Exception:
        payload["uptime_seconds"] = None
    try:
        import freshness
        guard = freshness.stale_guard()
        payload["data_freshness"] = {
            "latest_date": guard["latest_date"],
            "lag_trading_days": guard["lag_trading_days"],
            "threshold": guard["threshold"],
            "stale": guard["stale"],
        }
    except Exception:
        payload["data_freshness"] = None
    try:
        from data_refresh_config import load_config
        _cfg = load_config()
        payload["last_refresh_status"] = {
            "last_refresh": _cfg.get("last_refresh"),
            "status": _cfg.get("last_refresh_status"),
            "scheduled_enabled": _cfg.get("scheduled_enabled"),
            "pull_enabled": _cfg.get("pull_enabled"),
        }
    except Exception:
        payload["last_refresh_status"] = None
    try:
        from reliability import checks
        _rep = checks.get_report() or {}
        payload["self_check"] = {
            "ts": _rep.get("ts"),
            "healthy": _rep.get("healthy"),
            "ok_count": _rep.get("ok_count"),
            "warn_count": _rep.get("warn_count"),
            "fail_count": _rep.get("fail_count"),
        }
    except Exception:
        payload["self_check"] = None
    return payload


@app.get("/metrics")
async def prometheus_metrics(_: dict = Depends(get_admin_user)):
    """FR-3.17.12: Prometheus 指标导出 (text/plain, V4.1: 仅管理员)"""
    from fastapi.responses import PlainTextResponse
    from metrics import render_metrics
    return PlainTextResponse(render_metrics(), media_type="text/plain; version=0.0.4; charset=utf-8")


if __name__ == "__main__":
    import uvicorn
    # 6.4.1 (FR-643c): 绑定端口前做前置体检 — 端口占用/依赖缺失/目录不可写/库损坏
    # 必须给出可处置原因并写入 data/startup_check.json，而不是抛裸栈退出。
    import startup_guard
    _pre = startup_guard.preflight(host=settings.HOST, port=settings.PORT)
    startup_guard.log_report(_pre)
    if not _pre.get("ok"):
        sys.exit(startup_guard.EXIT_BLOCKED)
    uvicorn.run(app, host=settings.HOST, port=settings.PORT)
