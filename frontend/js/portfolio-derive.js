// quant-calendar: 组合持仓实时派生纯函数 (v7.58 FR-759-U09)
// 口径与 backend/api/v1/portfolio.py `_position_view` / `_build_summary` 逐字段一致 (四舍五入 2 位)。
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.QuantPortfolioDerive = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  function _round2(v) {
    var n = Number(v);
    if (!isFinite(n)) return n;
    return Math.round((n + (n >= 0 ? 1 : -1) * 1e-9) * 100) / 100;
  }
  function _num(v) {
    if (v === null || v === undefined || v === '') return null;
    var n = Number(v);
    return isNaN(n) ? null : n;
  }

  // 单只持仓 + 实时报价 → 展示视图 (公式镜像 _position_view / _day_profit)
  function derivePosition(p, quote) {
    var out = Object.assign({}, p);
    out._rt = false;
    var price = _num(p.close);
    var pct = _num(p.pct_chg);
    var fromRt = false;
    if (quote) {
      var qp = _num(quote.price);
      var qc = _num(quote.change_pct);
      if (qp !== null) { price = qp; fromRt = true; }
      if (qc !== null) { pct = qc; fromRt = true; }
    }
    if (price === null) {
      out.data_available = false;
      out.close = null; out.pct_chg = null; out.market_value = null;
      out.float_profit = null; out.float_profit_pct = null; out.day_profit = null;
      return out;
    }
    var cost = _round2(_num(p.cost_price) || 0);
    var qty = _round2(_num(p.quantity) || 0);
    var priceR = _round2(price);
    var pctR = pct !== null ? _round2(pct) : null;
    out.cost_price = cost;
    out.quantity = qty;
    out.close = priceR;
    out.pct_chg = pctR;
    out.market_value = _round2(priceR * qty);
    out.float_profit = _round2((priceR - cost) * qty);
    out.float_profit_pct = cost ? _round2((priceR - cost) / cost * 100) : null;
    out.day_profit = (pctR !== null && pctR !== -100)
      ? _round2(qty * priceR * pctR / (100 + pctR)) : null;
    out.data_available = true;
    out._rt = fromRt;
    return out;
  }

  // 组合汇总 (镜像 _build_summary)
  function summarize(views, base) {
    var list = Array.isArray(views) ? views : [];
    var totalCost = 0;
    list.forEach(function (p) {
      totalCost += (_num(p.cost_price) || 0) * (_num(p.quantity) || 0);
    });
    var out = Object.assign({}, base || {});
    out.total_cost = _round2(totalCost);
    out.total_market_value = null;
    out.float_profit = null;
    out.float_profit_pct = null;
    out.day_profit = null;
    out.day_profit_pct = null;
    out.cumulative_profit = null;
    out.data_available = false;
    out.note = '数据暂不可用';
    out._rt = false;
    var avail = list.filter(function (p) { return p && p.data_available; });
    if (!avail.length) {
      if (!list.length) out.note = '';
      return out;
    }
    var totalMv = 0, costBase = 0, floatProfit = 0, dayProfit = 0, anyRt = false;
    avail.forEach(function (p) {
      totalMv += p.market_value;
      costBase += p.cost_price * p.quantity;
      floatProfit += p.float_profit;
      if (p.day_profit !== null && p.day_profit !== undefined) dayProfit += p.day_profit;
      if (p._rt) anyRt = true;
    });
    var yesterdayMv = totalMv - dayProfit;
    out.total_market_value = _round2(totalMv);
    out.float_profit = _round2(floatProfit);
    out.float_profit_pct = costBase ? _round2(floatProfit / costBase * 100) : null;
    out.day_profit = _round2(dayProfit);
    out.day_profit_pct = yesterdayMv ? _round2(dayProfit / yesterdayMv * 100) : null;
    out.cumulative_profit = _round2(floatProfit);
    out.data_available = avail.length === list.length;
    out.note = out.data_available ? '' : '部分数据暂不可用';
    out._rt = anyRt;
    return out;
  }

  return { derivePosition: derivePosition, summarize: summarize, _round2: _round2 };
});
