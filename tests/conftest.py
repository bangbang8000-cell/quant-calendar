"""pytest configuration — fixtures and mocks"""
import sys
import os
import re
import tempfile
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

# Force test mode: don't touch real .env during tests
os.environ.setdefault('FERNET_KEY', 'test-fernet-key-not-for-production-use-32bytes!!')


@pytest.fixture(autouse=True)
def clear_ttl_cache():
    """每个用例前清空进程内 TTL 缓存（v7.3.2）。

    研究接口（backtest-lab / sentiment-pulse / lhb-topology）加了服务端缓存，
    若不隔离，前一个用例的缓存会让后一个用例的"降级路径"直接命中旧结果。
    """
    import ttl_cache
    ttl_cache.clear()
    yield
    ttl_cache.clear()


@pytest.fixture(scope='session', autouse=True)
def patch_users_file():
    """Use temp path so UserManager auto-creates admin+guest"""
    import paths
    old = paths.USERS_FILE
    paths.USERS_FILE = os.path.join(tempfile.mkdtemp(), 'users.json')
    yield
    paths.USERS_FILE = old


@pytest.fixture(scope='session', autouse=True)
def patch_data_dir():
    """Use temp dir for all data files during tests"""
    import paths
    import db
    old_data = paths.DATA_DIR
    tmp = tempfile.mkdtemp(prefix='qc-test-data-')
    paths.DATA_DIR = tmp

    # v3.18 (FR-3.18.12): 统一重定向全部数据文件常量 (此前仅 users/db/ai_config,
    # 其余常量在 import 时捕获真实 DATA_DIR 导致写真实 data/ 污染)
    _DATA_FILE_KEYS = (
        'USERS_FILE', 'STOCK_INFO_FILE', 'MERRILL_CACHE_FILE', 'MERRILL_HISTORY_FILE',
        'MERRILL_SNAPSHOT_FILE', 'MARKET_CACHE_FILE', 'CONSENSUS_DATA_FILE',
        'AI_CONFIG_FILE', 'AI_EVALUATION_HISTORY_FILE', 'AUTO_EVALUATE_CONFIG_FILE',
        'GROUPS_FILE',
    )
    _saved = {}
    for _key in _DATA_FILE_KEYS:
        _old = getattr(paths, _key, None)
        _saved[_key] = _old
        if _old:
            setattr(paths, _key, os.path.join(tmp, os.path.basename(_old)))
    # 关键修复: db 模块在导入时即捕获 DATA_DIR/DB_FILE (db.py:18),
    # 若不重定向, 测试会读写真实 data/app.db 造成跨测试/跨会话污染
    # BUG-FIX (v5.3.9): 重定向 datasource_config.json — 此前漏掉, 测试 save_datasource_config
    # 会把占位符 token 写进真实 data/datasource_config.json, 污染 dev 运行配置
    try:
        import data_sources as _ds
        _old_dsc = getattr(_ds, 'DATASOURCE_CONFIG_FILE', None)
        if _old_dsc:
            _ds.DATASOURCE_CONFIG_FILE = os.path.join(tmp, 'datasource_config.json')
    except Exception:
        _old_dsc = None
    old_db_data_dir = db.DATA_DIR

    old_db_file = db.DB_FILE
    db.DATA_DIR = tmp
    db.DB_FILE = os.path.join(tmp, 'app.db')
    # v3.21: strategy_db 同源隔离 (strategy.db 含参数方案/运行记录)
    import strategy_db as _sdb
    _old_sdb_dir = getattr(_sdb, 'DATA_DIR', None)
    _old_sdb_file = getattr(_sdb, 'DB_FILE', None)
    _sdb.DATA_DIR = tmp
    _sdb.DB_FILE = os.path.join(tmp, 'strategy.db')
    yield
    paths.DATA_DIR = old_data
    try:
        if _old_dsc is not None:
            import data_sources as _ds2
            _ds2.DATASOURCE_CONFIG_FILE = _old_dsc
    except Exception:
        pass

    for _key, _val in _saved.items():
        setattr(paths, _key, _val)
    db.DATA_DIR = old_db_data_dir
    db.DB_FILE = old_db_file
    if _old_sdb_dir is not None:
        _sdb.DATA_DIR = _old_sdb_dir
    if _old_sdb_file is not None:
        _sdb.DB_FILE = _old_sdb_file


@pytest.fixture
def isolated_watchlist_store(tmp_path, monkeypatch):
    """自选池行数据隔离 (2026-09-21): SQLite 与 JSON 双路径都指向本用例的临时目录

    背景: patch_data_dir 的 db.DB_FILE 是 **session 级**共享；一旦前序用例建过表，
    db.schema_ok() 对后续用例也为真，_load_watchlist 便从共享 SQLite 读数据 ——
    仅 monkeypatch BASE_USERS_DIR 的用例会看到上个用例写入的自选行
    (实测: test_import_all_invalid_rejected 断言空池却拿到上个用例的 2 行;
     单独跑该用例时 schema_ok() 为假走 JSON 回退, 因此表现为「顺序相关偶发红」)。
    """
    import db
    monkeypatch.setattr(db, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(db, "DB_FILE", str(tmp_path / "app.db"))
    db.init_db()
    yield


@pytest.fixture
def mock_settings():
    """Mock config.settings"""
    from unittest.mock import patch
    with patch('config.settings') as mock:
        mock.SECRET_KEY = 'test-secret'
        mock.ALGORITHM = 'HS256'
        mock.ACCESS_TOKEN_EXPIRE_MINUTES = 30
        mock.FERNET_KEY = 'test-fernet-key'
        yield mock


@pytest.fixture
def sample_stock_data():
    """Standard test stock data"""
    return {
        'stock_code': '000001.SZ',
        'stock_name': '平安银行',
        'has_kline': True,
        'has_fundamentals': True,
        'latest': {
            'date': '2026-07-14',
            'open': 12.50, 'close': 12.80,
            'low': 12.30, 'high': 12.90,
            'volume': 50000000,
            'ma5': 12.60, 'ma10': 12.40, 'ma20': 12.20,
            'pct_chg': 2.4,
        },
        'rsi': 58.5,
        'macd': {'dif': 0.15, 'dea': 0.10, 'hist': 0.05},
        'ma_alignment': '多头排列',
        'fundamentals': {
            'pe': 6.5, 'pb': 0.85,
            'turnover_rate': 1.2,
            'total_mv': 250000000000,
            'data_source': 'tushare',
        }
    }


@pytest.fixture
def sample_csv_content():
    """Sample strategy CSV content"""
    return (
        "代码,名称,最新价,涨跌幅,趋势评分,动量评分\n"
        "000001.SZ,平安银行,12.80,2.40,85,72\n"
        "600036.SH,招商银行,38.50,1.20,90,78\n"
        "000858.SZ,五粮液,145.00,-0.50,65,55\n"
    )


# ─── 6.3.1 (T-6.3.1.7): 拆分产物覆盖率统计 ─────────────────────────
# 6.3.0 结构分治（T-6.3.0.5~.10）把大页面拆成同目录片段（view-partN.js / logic-*.js），
# app-logic 亦按域下沉。拆分后文件变多，容易出现「拆出来的新文件没测到」——
# 本清单把全部拆分产物纳入覆盖率统计：每个产物必须至少有一个消费方
# （模板装配 / 逻辑片段注册 / 测试直接引用），否则视为孤儿产物（拆分后无人使用）。
BASE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SPLIT_PRODUCTS_630 = (
    # app-logic 按域下沉（T-6.3.0.10）
    'frontend/js/app-logic/shell.js',
    'frontend/js/app-logic/workspace.js',
    'frontend/js/app-logic/detail.js',
    'frontend/js/app-logic/runtime.js',
    # 页面模板片段 + 装配（T-6.3.0.5~.9）
    'frontend/js/components/ai/view.js',
    'frontend/js/components/ai/view-part1.js',
    'frontend/js/components/ai/view-part2.js',
    'frontend/js/components/research/view.js',
    'frontend/js/components/research/view-part1.js',
    'frontend/js/components/research/view-part2.js',
    'frontend/js/components/shortterm/view.js',
    'frontend/js/components/shortterm/view-part1.js',
    'frontend/js/components/shortterm/view-part2.js',
    'frontend/js/components/strategies/view.js',
    'frontend/js/components/strategies/view-part1.js',
    'frontend/js/components/strategies/view-part2.js',
    'frontend/js/components/system/view.js',
    'frontend/js/components/system/view-part1.js',
    'frontend/js/components/system/view-part1b.js',
    'frontend/js/components/system/view-part2.js',
    'frontend/js/components/system/view-part2b.js',
    # 页面逻辑域片段（T-6.3.0.6~.9）
    'frontend/js/components/research/logic-market-review.js',
    'frontend/js/components/research/logic-factor.js',
    'frontend/js/components/research/logic-history.js',
    'frontend/js/components/shortterm/logic-tour.js',
    # 自选池逻辑域片段（T-6.3.0.8）
    'frontend/js/watchlist/history.js',
    'frontend/js/watchlist/list.js',
    'frontend/js/watchlist/analytics.js',
    'frontend/js/watchlist/realtime.js',
)

# 豁免: 产物 -> 理由（须成立；目前无豁免项）
SPLIT_PRODUCT_EXEMPT = {}

_test_sources_cache = None


def _test_sources():
    """tests/ 下全部 .py 源文件 (排除 golden/缓存) → [(相对路径, 源码)]"""
    global _test_sources_cache
    if _test_sources_cache is None:
        tests_dir = os.path.dirname(os.path.abspath(__file__))
        out = []
        for dirpath, dirnames, filenames in os.walk(tests_dir):
            dirnames[:] = [d for d in dirnames if d not in ('__pycache__', 'parity_golden')]
            for fn in sorted(filenames):
                if not fn.endswith('.py'):
                    continue
                p = os.path.join(dirpath, fn)
                with open(p, encoding='utf-8', errors='ignore') as f:
                    out.append((os.path.relpath(p, BASE_ROOT).replace('\\', '/'), f.read()))
        _test_sources_cache = out
    return _test_sources_cache


def _registered_sidecars():
    """page_source 登记的逻辑域片段清单（单一来源，避免两处清单漂移）"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import page_source
    out = set()
    for names in page_source._LOGIC_SIDECARS.values():
        out.update(names)
    return out


def split_product_consumers(rel):
    """拆分产物的消费方列表；空列表 = 孤儿产物（无装配/注册/引用）"""
    full = os.path.join(BASE_ROOT, rel.replace('/', os.sep))
    if not os.path.exists(full):
        return ['缺失: 清单登记的文件不存在']
    consumers = []
    with open(full, encoding='utf-8', errors='ignore') as f:
        src = f.read()

    # 1) 逻辑片段注册: page_source 前置拼接回注册文件（历史单文件源码断言透明复用）
    if rel in _registered_sidecars():
        consumers.append('注册: page_source 逻辑片段')

    # 2) 模板消费: 片段由同目录 view.js 装配; view.js 本身由注册文件 template 引用
    d = os.path.dirname(full)
    stem = os.path.basename(rel)[:-3]
    if stem == 'view':
        reg = os.path.join(os.path.dirname(d), os.path.basename(d) + '-page.js')
        if os.path.exists(reg):
            with open(reg, encoding='utf-8', errors='ignore') as f:
                if re.search(r'\.view\b', f.read()):
                    consumers.append('装配: %s' % os.path.relpath(reg, BASE_ROOT).replace('\\', '/'))
    else:
        sibling = os.path.join(d, 'view.js')
        m = re.search(r'window\.__quantModules\.\w+\.(\w+)\s*=', src)
        key = m.group(1) if m else stem.replace('-', '')
        if os.path.exists(sibling):
            with open(sibling, encoding='utf-8', errors='ignore') as f:
                if re.search(r'\.%s\b' % re.escape(key), f.read()):
                    consumers.append('装配: %s' % os.path.relpath(sibling, BASE_ROOT).replace('\\', '/'))

    # 3) 测试直接引用: 至少一个测试文件在源码中引用该产物的路径
    suffix = rel.replace('frontend/', '')
    for tname, tsrc in _test_sources():
        if rel in tsrc or suffix in tsrc:
            consumers.append('引用: %s' % tname)
            break
    return consumers


@pytest.fixture(scope='session')
def split_product_coverage():
    """{产物: [消费方]} — 供拆分产物覆盖率门禁断言无孤儿"""
    return {rel: split_product_consumers(rel) for rel in SPLIT_PRODUCTS_630}
