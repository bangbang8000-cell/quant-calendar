#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.31 (FR-C3): 回测可信度审计 — DSR / PBO(CSCV) / Bootstrap 区间。

设计依据（业界公开方法论）：
- Deflated Sharpe Ratio (Bailey & López de Prado, 2014)：按试验次数、偏度、峰度
  折减观察到的 Sharpe，输出「真实优势 > 0」的概率。
- Probability of Backtest Overfitting (Bailey et al., 2014)：CSCV 把收益矩阵切成
  S 个块，枚举各半的训练/测试组合，统计「样本内最优策略在样本外落到中位数以下」
  的比例。PBO 的零假设值是 0.5，不是 1。
- Bootstrap 置信区间：对日收益重采样，给年化收益与最大回撤的区间。

本模块只做纯计算，不取数、不落盘；数据不足一律返回 None + 原因，不补零。
"""
import math
from itertools import combinations
from statistics import NormalDist
from typing import Dict, List, Optional

import numpy as np

ANNUAL_DAYS = 252
EULER_GAMMA = 0.5772156649015329


def _as_array(returns) -> np.ndarray:
    arr = np.asarray([float(x) for x in returns if x is not None], dtype=float)
    return arr[np.isfinite(arr)]


def _sharpe(arr: np.ndarray, risk_free: float = 0.0) -> float:
    if arr.size < 2:
        return 0.0
    std = float(arr.std(ddof=1))
    if std <= 1e-12:
        return 0.0
    return (float(arr.mean()) - risk_free / ANNUAL_DAYS) / std


def _moments(arr: np.ndarray):
    if arr.size < 4:
        return 0.0, 3.0
    mean = arr.mean()
    std = arr.std(ddof=0)
    if std <= 1e-12:
        return 0.0, 3.0
    skew = float(((arr - mean) ** 3).mean() / std ** 3)
    kurt = float(((arr - mean) ** 4).mean() / std ** 4)
    return skew, kurt


def expected_max_sharpe(n_trials: int, sr_std: float) -> Optional[float]:
    """N 次独立试验下、真实优势为零时的期望最大 Sharpe（False Strategy Theorem）。"""
    if n_trials < 1 or sr_std <= 0:
        return None
    if n_trials == 1:
        return 0.0
    nd = NormalDist()
    a = nd.inv_cdf(1.0 - 1.0 / n_trials)
    b = nd.inv_cdf(1.0 - 1.0 / (n_trials * math.e))
    return sr_std * ((1.0 - EULER_GAMMA) * a + EULER_GAMMA * b)


def deflated_sharpe_ratio(returns, n_trials: int = 1,
                          sr_std: Optional[float] = None,
                          risk_free: float = 0.0) -> Dict:
    """年化 Sharpe 的 DSR。

    返回 {sharpe, sr0, dsr, n_trials, n_obs, reason}。
    ``sr_std`` 缺省时用 1/sqrt(T) 近似（单策略、无试验分布时的保守做法）。
    """
    arr = _as_array(returns)
    n = int(arr.size)
    if n < 30:
        return {'sharpe': None, 'sr0': None, 'dsr': None,
                'n_trials': int(n_trials), 'n_obs': n,
                'reason': '样本不足（<30 个交易日）'}
    sr_daily = _sharpe(arr, risk_free)
    sr_ann = sr_daily * math.sqrt(ANNUAL_DAYS)
    if sr_std is None:
        sr_std = 1.0 / math.sqrt(max(n, 1))
    sr0_ann = expected_max_sharpe(max(1, int(n_trials)), sr_std)
    if sr0_ann is None:
        return {'sharpe': round(sr_ann, 4), 'sr0': None, 'dsr': None,
                'n_trials': int(n_trials), 'n_obs': n,
                'reason': '试验次数或 Sharpe 方差非法'}
    skew, kurt = _moments(arr)
    denom_sq = 1.0 - skew * sr_daily + (kurt - 1.0) / 4.0 * sr_daily ** 2
    denom = math.sqrt(denom_sq) if denom_sq > 0 else 0.0
    if denom <= 0:
        return {'sharpe': round(sr_ann, 4), 'sr0': round(sr0_ann, 4), 'dsr': None,
                'n_trials': int(n_trials), 'n_obs': n,
                'reason': '收益分布退化（偏度/峰度导致方差非正）'}
    z = (sr_ann - sr0_ann) * math.sqrt(max(n - 1, 1)) / denom
    dsr = NormalDist().cdf(z)
    return {
        'sharpe': round(sr_ann, 4),
        'sr0': round(sr0_ann, 4),
        'dsr': round(dsr, 4),
        'n_trials': int(n_trials),
        'n_obs': n,
        'skew': round(skew, 4),
        'kurtosis': round(kurt, 4),
        'pass': bool(dsr >= 0.95),
        'reason': '' if dsr >= 0.95 else 'DSR < 0.95，证据不足以拒绝「无优势」',
    }


def _block_sharpes(mat: np.ndarray, blocks: List[np.ndarray]) -> np.ndarray:
    """每个块上每个策略的 Sharpe（列=策略）。"""
    out = np.zeros((len(blocks), mat.shape[1]), dtype=float)
    for i, idx in enumerate(blocks):
        seg = mat[idx, :]
        mean = seg.mean(axis=0)
        std = seg.std(axis=0, ddof=1)
        std[std <= 1e-12] = np.nan
        out[i, :] = mean / std
    return out


def pbo_cscv(returns_matrix, n_blocks: int = 10) -> Dict:
    """Probability of Backtest Overfitting（CSCV）。

    Args:
        returns_matrix: T×N（行=日期，列=策略/参数变体）
        n_blocks: 块数，必须为偶数（默认 10 → C(10,5)=252 个组合）

    返回 {pbo, n_trials, n_blocks, n_combinations, reason}。
    """
    mat = np.asarray(returns_matrix, dtype=float)
    if mat.ndim != 2 or mat.shape[0] < n_blocks or mat.shape[1] < 2:
        return {'pbo': None, 'n_trials': int(mat.shape[1]) if mat.ndim == 2 else 0,
                'n_blocks': n_blocks, 'n_combinations': 0,
                'reason': '数据不足（需 T>=n_blocks 且 N>=2）'}
    if n_blocks % 2 != 0:
        n_blocks -= 1
    T, N = mat.shape
    edges = np.linspace(0, T, n_blocks + 1).astype(int)
    blocks = [np.arange(edges[i], edges[i + 1]) for i in range(n_blocks)]
    half = n_blocks // 2
    combos = list(combinations(range(n_blocks), half))
    overfit = 0
    valid = 0
    for train_idx in combos:
        test_idx = [i for i in range(n_blocks) if i not in train_idx]
        train = np.concatenate([blocks[i] for i in train_idx])
        test = np.concatenate([blocks[i] for i in test_idx])
        if train.size < 2 or test.size < 2:
            continue
        sr_train = _sharpe_matrix(train, mat)
        sr_test = _sharpe_matrix(test, mat)
        best = int(np.nanargmax(sr_train))
        rank = int(np.sum(sr_test <= sr_test[best]))
        # 落到测试集后一半（含中位数以下）算过拟合
        if rank <= N / 2.0:
            overfit += 1
        valid += 1
    if valid == 0:
        return {'pbo': None, 'n_trials': N, 'n_blocks': n_blocks,
                'n_combinations': 0, 'reason': '无有效切分'}
    pbo = overfit / float(valid)
    return {
        'pbo': round(pbo, 4),
        'n_trials': N,
        'n_blocks': n_blocks,
        'n_combinations': valid,
        'pass': bool(pbo <= 0.5),
        'reason': '' if pbo <= 0.5 else 'PBO > 0.5，样本内最优在样本外大概率失效',
    }


def _sharpe_matrix(idx: np.ndarray, mat: np.ndarray) -> np.ndarray:
    seg = mat[idx, :]
    mean = seg.mean(axis=0)
    std = seg.std(axis=0, ddof=1)
    with np.errstate(divide='ignore', invalid='ignore'):
        out = np.where(std > 1e-12, mean / std, np.nan)
    return out


def bootstrap_ci(returns, n_boot: int = 1000, alpha: float = 0.05,
                 seed: int = 7) -> Dict:
    """对年化收益与最大回撤做 Bootstrap 区间（百分位法）。"""
    arr = _as_array(returns)
    if arr.size < 30:
        return {'annual_return': None, 'max_drawdown': None,
                'n_boot': 0, 'reason': '样本不足（<30）'}
    rng = np.random.default_rng(seed)
    anns, dds = [], []
    n = arr.size
    for _ in range(int(n_boot)):
        sample = rng.choice(arr, size=n, replace=True)
        eq = np.cumprod(1.0 + sample)
        anns.append(eq[-1] ** (ANNUAL_DAYS / n) - 1.0)
        peak = np.maximum.accumulate(eq)
        dds.append(float((eq / peak - 1.0).min()))
    lo, hi = alpha / 2.0, 1.0 - alpha / 2.0
    return {
        'annual_return': [round(float(np.quantile(anns, lo)), 4),
                          round(float(np.quantile(anns, hi)), 4)],
        'max_drawdown': [round(float(np.quantile(dds, lo)), 4),
                         round(float(np.quantile(dds, hi)), 4)],
        'n_boot': int(n_boot),
        'reason': '',
    }


def build_audit_report(returns, n_trials: int = 1,
                       returns_matrix=None, n_blocks: int = 10) -> Dict:
    """汇总审计报告：DSR + PBO + Bootstrap。

    ``returns_matrix`` 缺省时 PBO 返回 None（单策略无法做选择偏差检验）。
    """
    dsr = deflated_sharpe_ratio(returns, n_trials=n_trials)
    pbo = (pbo_cscv(returns_matrix, n_blocks=n_blocks)
           if returns_matrix is not None else
           {'pbo': None, 'n_trials': 0, 'n_blocks': n_blocks,
            'n_combinations': 0, 'reason': '未提供多策略收益矩阵'})
    ci = bootstrap_ci(returns)
    overall = bool(dsr.get('pass')) and (pbo.get('pbo') is None or pbo.get('pass'))
    return {
        'dsr': dsr,
        'pbo': pbo,
        'bootstrap': ci,
        'overall_pass': overall,
        'note': ('DSR>=0.95 且 PBO<=0.5' if overall
                 else '存在未通过项，结论需谨慎（见 dsr/pbo.reason）'),
    }
