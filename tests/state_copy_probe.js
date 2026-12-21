/**
 * FR-754-U02: 四态文案单一来源探针 (Node, 无浏览器)
 * 输出: 五语表 / 语言包委托情况 / 10 个二级页 state.* 合规统计。
 */
'use strict';
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const FRONTEND = path.join(ROOT, 'frontend');
const copy = require(path.join(FRONTEND, 'js', 'state-copy.js'));

const LOCALES = ['zh-CN', 'zh-TW', 'en', 'ja', 'ko'];
const PAGES = [
  'ai/view-part1.js', 'ai/view-part2.js', 'calendar-page.js', 'focus-view.js',
  'research/view-part1.js', 'research/view-part2.js', 'shortterm/view-part1.js',
  'shortterm/view-part2.js', 'strategies/view-part1.js', 'system/view-part1.js',
];

const table = {};
const delegation = { all: true, missing: [] };
const scSrc = fs.readFileSync(path.join(FRONTEND, 'js', 'state-copy.js'), 'utf8');
const mergeOk = scSrc.indexOf('i18n.messages') !== -1 && scSrc.indexOf('api.flat(l') !== -1;
LOCALES.forEach(function (lang) {
  table[lang] = copy.flat(lang);
  const localePath = path.join(FRONTEND, 'js', 'locales', lang + '.js');
  const src = fs.readFileSync(localePath, 'utf8');
  // 单一来源: 语言包不得再抄规范 key; 规范 key 由 state-copy.js 动态装载后并入 i18n.messages
  const leak = Object.keys(table[lang]).some(function (k) { return src.indexOf("'" + k + "'") !== -1; });
  const ok = mergeOk && !leak;
  if (!ok) {
    delegation.all = false;
    delegation.missing.push(lang);
  }
});

// 游离硬编码: qc-state-panel 标签上直接写中文 title/desc (含 inline 字面量绑定)
const HARD = /(?:\s|:)(?:title|desc)\s*=\s*(?:"[^"]*[\u4e00-\u9fff][^"]*"|"'[^']*[\u4e00-\u9fff][^']*'")/;
const pages = {};
PAGES.forEach(function (rel) {
  const src = fs.readFileSync(path.join(FRONTEND, 'js', 'components', rel), 'utf8');
  const tags = src.match(/<qc-state-panel\b[\s\S]*?>/g) || [];
  const hardcoded = [];
  let compliant = 0;
  tags.forEach(function (tag) {
    // 三元分支承载后端状态语义 (如 non_trading_day), 不属游离四态文案; 其余字面量必须委托 state-copy
    if (!HARD.test(tag) || / \? /.test(tag)) compliant += 1;
    else hardcoded.push(tag.replace(/\s+/g, ' ').slice(0, 140));
  });
  pages[rel] = { panels: tags.length, compliant: compliant, hardcoded: hardcoded };
});

process.stdout.write(JSON.stringify({
  validate: copy.validate(),
  copy: table,
  delegation: delegation,
  pages: pages,
}));
