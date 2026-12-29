// v7.58 组合派生跨语言对拍 runner: stdin {positions:[], quote:{}|null} → stdout {views, summary}
'use strict';
const D = require('../frontend/js/portfolio-derive.js');
let buf = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', function (c) { buf += c; });
process.stdin.on('end', function () {
  const input = JSON.parse(buf || '{}');
  const map = input.quotes || null;
  const views = (input.positions || []).map(function (p) {
    const quote = map ? (map[p.stock_code] || null) : (input.quote || null);
    return D.derivePosition(p, quote);
  });
  const summary = D.summarize(views, null);
  process.stdout.write(JSON.stringify({ views: views, summary: summary }));
});
