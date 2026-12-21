/**
 * FR-754-V01: 14 套主题键盘可达静态探针 (Node, 纯静态无浏览器依赖)
 * - 以最小 DOM shim 执行运行期唯一权威 frontend/js/themes.js, 收集 14 套内联令牌;
 * - 解析 CSS (支持 QC_A11Y_CSS_DIR 注入) 计算 :focus-visible / 触控目标 / sticky 遮挡。
 * stdout: JSON { configs: { "light:45": {...}, ... } }
 */
'use strict';
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const FRONTEND = path.join(ROOT, 'frontend');
const CSS_DIR = process.env.QC_A11Y_CSS_DIR || path.join(FRONTEND, 'css');

// ── 运行期主题令牌 (与 tests/color_probe.js 同源) ──
const store = {};
const root = {
  style: {
    setProperty: function (k, v) { store[k] = String(v); },
    removeProperty: function (k) { delete store[k]; },
  },
  setAttribute: function () {},
  getAttribute: function () { return null; },
};
global.window = {
  __quantModules: {},
  matchMedia: function () {
    return { matches: false, addEventListener: function () {}, addListener: function () {} };
  },
};
global.document = { documentElement: root, querySelector: function () { return null; } };
global.localStorage = { getItem: function () { return null; }, setItem: function () {} };

(0, eval)(fs.readFileSync(path.join(FRONTEND, 'js', 'themes.js'), 'utf8'));
const themes = global.window.__quantModules && global.window.__quantModules.themes;
if (!themes) {
  process.stderr.write('a11y_keyboard_probe: themes.js 未导出 __quantModules.themes\n');
  process.exit(2);
}

const MODES = ['light', 'dark'];
const HUES = [45, 220, 0, 140, 270, 320, -1];

// ── CSS 静态计算 ──
let raw = '';
const defs = {};
fs.readdirSync(CSS_DIR).filter(function (f) { return /\.css$/.test(f); }).forEach(function (f) {
  const src = fs.readFileSync(path.join(CSS_DIR, f), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
  raw += '\n' + src;
  const re = /(?:^|})?\s*([^{}]+)\{([^{}]*)\}/g;
  let m;
  while ((m = re.exec(src))) {
    const sel = m[1].trim();
    if (!/(^|,)\s*:root\s*$/.test(sel) && !/(^|,)\s*\[data-theme=/.test(sel)) continue;
    const body = m[2];
    const vre = /(--[a-zA-Z0-9-]+)\s*:\s*([^;]+);/g;
    let v;
    while ((v = vre.exec(body))) {
      if (!(v[1] in defs)) defs[v[1]] = v[2].trim();
    }
  }
});

function resolve(name, depth) {
  depth = depth || 0;
  if (depth > 8) return '';
  let value = (name in store) ? store[name] : defs[name];
  if (value == null) return '';
  value = String(value).replace(/!important/g, '').trim();
  const vr = /var\(\s*(--[a-zA-Z0-9-]+)\s*(?:,\s*([^)]*))?\)/g;
  let m;
  while ((m = vr.exec(value))) {
    const repl = resolve(m[1], depth + 1) || (m[2] || '').trim();
    value = value.replace(m[0], repl);
  }
  return value.trim();
}

function parseColor(value) {
  if (!value) return null;
  const s = String(value).trim();
  let m = /^#([0-9a-fA-F]{3,8})$/.exec(s);
  if (m) {
    let h = m[1];
    if (h.length === 3) h = h.split('').map(function (c) { return c + c; }).join('');
    if (h.length === 4) h = h.split('').map(function (c) { return c + c; }).join('');
    if (h.length === 6 || h.length === 8) {
      return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16),
        h.length === 8 ? parseInt(h.slice(6, 8), 16) / 255 : 1];
    }
    return null;
  }
  m = /^rgba?\(([^)]+)\)$/.exec(s);
  if (m) {
    const p = m[1].replace(/\//g, ' ').split(/[\s,]+/).filter(Boolean);
    if (p.length >= 3) return [Number(p[0]), Number(p[1]), Number(p[2]), p.length > 3 ? Number(p[3]) : 1];
  }
  m = /^hsla?\(([^)]+)\)$/.exec(s);
  if (m) {
    const p = m[1].replace(/\//g, ' ').split(/[\s,]+/).filter(Boolean);
    const h = parseFloat(p[0]) / 360, sa = parseFloat(p[1]) / 100, li = parseFloat(p[2]) / 100;
    const a = p.length > 3 ? parseFloat(p[3]) : 1;
    function f(n) {
      const k = (n + h * 12) % 12;
      return li - sa * Math.min(li, 1 - li) * Math.max(-1, Math.min(k - 3, 9 - k, 1));
    }
    return [Math.round(f(0) * 255), Math.round(f(8) * 255), Math.round(f(4) * 255), a];
  }
  return null;
}

// 焦点环: :focus-visible 规则必须存在且 outline 非 none
const focusVisible = /:focus-visible(?![-\w])[^{}]*\{[^{}]*outline\s*:\s*(?!none\b|0\b)[^;}]+/i.test(raw);
// 焦点不遮挡: :focus-visible 需带 scroll-margin-top, 且 >= sticky top + 24px
const stickyTopMatches = [];
const stickyRule = /\{([^{}]*position\s*:\s*sticky[^{}]*)\}/gi;
let sm;
while ((sm = stickyRule.exec(raw))) {
  const top = /top\s*:\s*(-?\d+(?:\.\d+)?)px/i.exec(sm[1]);
  if (top) stickyTopMatches.push(Math.abs(parseFloat(top[1])));
}
const stickyMaxTop = stickyTopMatches.length ? Math.max.apply(null, stickyTopMatches) : 0;
const smMatch = /:focus-visible[^{}]*\{[^{}]*scroll-margin-top\s*:\s*([^;}]+)/i.exec(raw);
const scrollMarginRaw = smMatch ? resolveTokenText(smMatch[1]) : '';
const smPx = /(-?\d+(?:\.\d+)?)px/.exec(scrollMarginRaw);
const scrollMargin = smPx ? parseFloat(smPx[1]) : 0;
function resolveTokenText(text) {
  const vr = /var\(\s*(--[a-zA-Z0-9-]+)\s*(?:,\s*([^)]*))?\)/g;
  return String(text).replace(vr, function (_all, name, fallback) {
    return resolve(name) || (fallback || '').trim();
  });
}
const stickySafe = !!smMatch && scrollMargin >= stickyMaxTop + 24;

// 触控目标: --qc-hit-min 最小值 (WCAG 2.2 2.5.8 >= 24px)
const hitValues = [];
const hitRe = /--qc-hit-min\s*:\s*(\d+(?:\.\d+)?)px/g;
let hm;
while ((hm = hitRe.exec(raw))) hitValues.push(parseFloat(hm[1]));
const targetMinPx = hitValues.length ? Math.min.apply(null, hitValues) : 0;

const configs = {};
MODES.forEach(function (mode) {
  HUES.forEach(function (hue) {
    themes.applyTheme(mode, hue);
    configs[mode + ':' + hue] = {
      focusVisible: focusVisible,
      ring: parseColor(resolve('--qc-ring')),
      canvas: parseColor(resolve('--surface-canvas')),
      card: parseColor(resolve('--surface-card')),
      targetMinPx: targetMinPx,
      stickySafe: stickySafe,
      stickyMaxTop: stickyMaxTop,
      scrollMargin: scrollMargin,
    };
  });
});

process.stdout.write(JSON.stringify({ configs: configs }));
