"""FR-PF-Q03 (v7.42): 冷启动缺失数据文件不应产生 ERROR 日志.

背景: v7.40 部署后首次启动, ai_evaluation_history.json / index_eval_cache.json
不存在时, _load_* 的 except Exception 用 logger.exception 把「文件不存在」
这个正常首启状态打成 ERROR 堆栈, 污染日志 (memory/2026-12-14.md:166).

判据 (PRD FR-PF-Q03):
- 文件不存在 → 返回空结构, 不产生 ERROR
- JSON 损坏 → 仍产生 ERROR (真异常不能静默)
"""
import logging
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))


@pytest.fixture
def cold_dir(tmp_path, monkeypatch):
    """把 DATA_DIR 与相关文件常量指向空临时目录 (实例化前重定向)."""
    import paths
    monkeypatch.setattr(paths, 'DATA_DIR', str(tmp_path))
    monkeypatch.setattr(
        paths, 'AI_EVALUATION_HISTORY_FILE',
        os.path.join(str(tmp_path), 'ai_evaluation_history.json'),
    )
    return str(tmp_path)


def _make_evaluator(cold_dir):
    from ai_eval import AIEvaluator
    return AIEvaluator(config_file=os.path.join(cold_dir, 'ai_config.json'))


def _load_history_direct(cold_dir):
    """直接走 _load_history_for, 避免 AIEvaluator 构造链的其他噪声."""
    from ai_eval import AIEvaluator
    return AIEvaluator._load_history_for(_make_evaluator(cold_dir), 'default')


def test_missing_history_file_no_error(cold_dir, caplog):
    """文件不存在: _load_history_for 返回 [], 不打 ERROR."""
    assert not os.path.exists(os.path.join(cold_dir, 'ai_evaluation_history.json'))
    with caplog.at_level(logging.ERROR):
        result = _load_history_direct(cold_dir)
    assert result == []
    errs = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert not any('评估历史' in m for m in errs), f"首启不应报 ERROR: {errs}"


def test_missing_index_cache_no_error(cold_dir, caplog):
    """文件不存在: _load_index_eval_cache 返回 {}, 不打 ERROR."""
    assert not os.path.exists(os.path.join(cold_dir, 'index_eval_cache.json'))
    with caplog.at_level(logging.ERROR):
        ev = _make_evaluator(cold_dir)
    errs = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert not any('指数评估缓存' in m for m in errs), f"首启不应报 ERROR: {errs}"
    assert ev._index_eval_cache == {}


def test_missing_ai_config_no_error(cold_dir, caplog):
    """文件不存在: _load_config 返回默认配置, 不打 ERROR (第三处同类首启噪声)."""
    assert not os.path.exists(os.path.join(cold_dir, 'ai_config.json'))
    with caplog.at_level(logging.ERROR):
        ev = _make_evaluator(cold_dir)
    errs = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert not any('AI配置' in m for m in errs), f"首启不应报 ERROR: {errs}"
    assert ev.config['provider'] == 'codingplan'


def test_corrupt_history_still_logs_error(cold_dir, caplog):
    """JSON 损坏: 真异常, 必须保留 ERROR (不能因修首启把真错也静默)."""
    hist_dir = os.path.join(cold_dir, 'users', 'default')
    os.makedirs(hist_dir, exist_ok=True)
    with open(os.path.join(hist_dir, 'ai_evaluation_history.json'), 'w') as f:
        f.write('{not-json')
    with caplog.at_level(logging.ERROR):
        result = _load_history_direct(cold_dir)
    assert result == []
    errs = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert any('评估历史' in m for m in errs), "JSON 损坏必须报 ERROR"


def test_corrupt_index_cache_still_logs_error(cold_dir, caplog):
    """JSON 损坏: index cache 保留 ERROR."""
    with open(os.path.join(cold_dir, 'index_eval_cache.json'), 'w') as f:
        f.write('{bad')
    with caplog.at_level(logging.ERROR):
        ev = _make_evaluator(cold_dir)
    errs = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert any('指数评估缓存' in m for m in errs), "JSON 损坏必须报 ERROR"
    assert ev._index_eval_cache == {}
