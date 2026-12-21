/**
 * FR-754-V02: 空间效率静态审计 (Node, 纯静态无浏览器依赖)
 * 复刻 tests/e2e/ui_layout_audit.py 的拉伸率与无效空白卡判据的静态版:
 *   stretchRatio = 卡片类选择器 max(min-height) / 内容基线 200px
 *   无效空白卡 = 模板中既无文本绑定/字面文本、也无子组件的卡片容器 (骨架卡除外)
 * stdout JSON + reports/ui-audit/space-latest.json; 支持 QC_SPACE_CSS_DIR 注入验证改坏即红。
 */
'use strict';
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const FRONTEND = path.join(ROOT, 'frontend');
const CSS_DIR = process.env.QC_SPACE_CSS_DIR || path.join(FRONTEND, 'css');
const REPORT = process.env.QC_SPACE_REPORT || path.join(ROOT, 'reports', 'ui-audit', 'space-latest.json');
const BASELINE = 200;
const MAX_STRETCH = 1.2;

const CARD_SEL = /\.(?:card|stat-card|qc-stat|cal-pool-card|qc-card|today-hero)\b/i;
const SKELETON = /skeleton/i;

// ── CSS: 卡片拉伸率 ──
let css = '';
fs.readdirSync(CSS_DIR).filter(function (f) { return /\.css$/.test(f); }).forEach(function (f) {
  css += '\n' + fs.readFileSync(path.join(CSS_DIR, f), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
});
let maxMin = 0;
const ruleRe = /([^{}]+)\{([^{}]*)\}/g;
let rm;
while ((rm = ruleRe.exec(css))) {
  const sel = rm[1].trim();
  if (!CARD_SEL.test(sel) || SKELETON.test(sel)) continue;
  const mh = /(?:^|;)\s*min-height\s*:\s*(\d+(?:\.\d+)?)px/i.exec(rm[2]);
  if (mh) maxMin = Math.max(maxMin, parseFloat(mh[1]));
}
const stretchRatio = Math.round((maxMin / BASELINE) * 1000) / 1000;

// ── 模板: 无效空白卡 ──
function walk(dir, out) {
  fs.readdirSync(dir, { withFileTypes: true }).forEach(function (e) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out);
    else if (/\.(?:js|html)$/.test(e.name)) out.push(p);
  });
  return out;
}
const files = walk(path.join(FRONTEND, 'js'), []).concat([path.join(FRONTEND, 'index.html')]);
let totalCards = 0;
let blankCards = 0;
const blankSamples = [];
const opening = /<(div|section|article)\b[^>]*class\s*=\s*["'][^"']*\b(?:card|stat-card|qc-stat|cal-pool-card|qc-card|today-hero)\b[^"']*["'][^>]*>/gi;
files.forEach(function (file) {
  const src = fs.readFileSync(file, 'utf8');
  let om;
  while ((om = opening.exec(src))) {
    const tag = om[0];
    if (SKELETON.test(tag)) continue;
    const name = om[1].toLowerCase();
    const closeRe = new RegExp('</' + name + '\\s*>', 'gi');
    closeRe.lastIndex = om.index + tag.length;
    const cm = closeRe.exec(src);
    const windowEnd = om.index + tag.length + 4000;
    const end = cm ? Math.min(cm.index, windowEnd) : windowEnd;
    const inner = src.slice(om.index + tag.length, end);
    totalCards += 1;
    const plain = inner.replace(/<[^>]*>/g, ' ');
    const hasContent = /\{\{|t\s*\(|[\u4e00-\u9fffA-Za-z]{2}/.test(plain) || inner.indexOf('<qc-') !== -1;
    if (!hasContent) {
      blankCards += 1;
      if (blankSamples.length < 8) {
        blankSamples.push(path.relative(FRONTEND, file).replace(/\\/g, '/') + ': ' + tag.slice(0, 100));
      }
    }
  }
});
const blankRatio = totalCards ? Math.round((blankCards / totalCards) * 10000) / 10000 : 1;
const verdict = (stretchRatio <= MAX_STRETCH && blankCards === 0) ? 'PASS' : 'FAIL';

const out = {
  verdict: verdict,
  baselinePx: BASELINE,
  maxCardMinPx: maxMin,
  stretchRatio: stretchRatio,
  totalCards: totalCards,
  blankCards: blankCards,
  blankRatio: blankRatio,
  blankSamples: blankSamples,
  generatedAt: new Date().toISOString(),
};
fs.mkdirSync(path.dirname(REPORT), { recursive: true });
fs.writeFileSync(REPORT, JSON.stringify(out, null, 2), 'utf8');
process.stdout.write(JSON.stringify(out));
