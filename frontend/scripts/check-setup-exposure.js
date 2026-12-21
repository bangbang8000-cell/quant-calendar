// quant-calendar v7.52 (FR-752-A01) — 模板标识符 ⊆ setup 返回键 静态交叉校验
// 背景: v7.40 两次 P0 —— 模板引用了 setup 没 return 的标识符，Vue 运行时静默丢弃整棵子树
//       （标题在、内容空白、无红字）。check-templates.js 只做语法编译，挡不住这类事故。
// 本脚本不依赖浏览器/构建产物：自动发现全部全局注册组件（__quantComponents 下的对象字面量），
// 解析模板（含 window.__quantModules.* 片段拼接）与 setup() 最后一个 return {} 的顶层键，
// 求「模板根标识符 − setup 返回键 − props 键」差集。
// 用法:
//   node frontend/scripts/check-setup-exposure.js            全量（历史组件 WARN，新增组件 FAIL）
//   node frontend/scripts/check-setup-exposure.js --json     JSON 清单（供门禁测试比对）
//   node frontend/scripts/check-setup-exposure.js --strict  全量严格（历史差集也 FAIL）
//   node frontend/scripts/check-setup-exposure.js --fixture <file.js> [file2.js ...]
//       单文件/临时 fixture 按「新增组件」口径严格断言（差集非空即退出码 1）
'use strict';

const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');                 // frontend/
const REPO = path.resolve(ROOT, '..');
const GOLDEN_FILE = path.join(REPO, 'tests', 'parity_golden', 'frontend_components_630.json');

const COMPONENT_RE = /window\.__quantComponents\.([A-Za-z_$][\w$]*)\s*=\s*\{/g;
const GLOBAL_HEAD_RE = /window\.__quantModules\.([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*)\s*=(?!=)/g;
const LOCAL_CONST_RE = /(?:^|[;{}\s])(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=(?!=)\s*([^;]+);/gm;
const TPL_EXPR_RE = /template:\s*([^,\n]+)/;
const MUSTACHE_RE = /\{\{([\s\S]*?)\}\}/g;
const ATTR_RE = /(^|\s)((:|@|#|v-[\w:-]+)[^\s=]*)\s*=\s*(["'])([\s\S]*?)\4/g;
const PROPS_RE = /\bprops\s*:\s*([\{\[])/;

// Vue/JS 语言内建（模板中可直接用，不属于 setup 暴露面）
const BUILTINS = new Set([
  'true', 'false', 'null', 'undefined', 'NaN', 'Infinity',
  'in', 'of', 'var', 'let', 'const', 'function', 'return', 'typeof', 'instanceof', 'new',
  'this', 'window', 'document', 'console', 'Math', 'JSON', 'Date', 'String', 'Number',
  'Boolean', 'Array', 'Object', 'ParseInt', 'parseInt', 'parseFloat', 'isNaN',
  '$t', '$tc', '$emit', '$slots', '$attrs', '$refs', '$props', '$el', '$router', '$route',
  '$event', '$index', '$forceUpdate', '$nextTick', '$set', '$delete',
]);

// ── 基础扫描工具（与 tests/behavior_parity.py 的同名函数保持同语义） ──

function scanExpr(text, pos) {
  let depth = 0, quote = null, esc = false;
  for (let i = pos; i < text.length; i += 1) {
    const ch = text[i];
    if (quote) {
      if (esc) esc = false;
      else if (ch === '\\') esc = true;
      else if (ch === quote) quote = null;
      continue;
    }
    if (ch === '"' || ch === "'" || ch === '`') quote = ch;
    else if (ch === '(' || ch === '[' || ch === '{') depth += 1;
    else if (ch === ')' || ch === ']' || ch === '}') depth -= 1;
    else if (ch === ';' && depth === 0) return text.slice(pos, i);
  }
  return null;
}

function matchBrace(text, start) {
  if (text[start] !== '{') return -1;
  let depth = 0, quote = null, esc = false;
  for (let i = start; i < text.length; i += 1) {
    const ch = text[i];
    if (quote) {
      if (esc) esc = false;
      else if (ch === '\\') esc = true;
      else if (ch === quote) quote = null;
      continue;
    }
    if (ch === '"' || ch === "'" || ch === '`') quote = ch;
    else if (ch === '{') depth += 1;
    else if (ch === '}') {
      depth -= 1;
      if (depth === 0) return i;
    }
  }
  return -1;
}

function splitTopLevelPlus(expr) {
  const parts = [];
  let depth = 0, quote = null, esc = false, start = 0;
  for (let i = 0; i < expr.length; i += 1) {
    const ch = expr[i];
    if (quote) {
      if (esc) esc = false;
      else if (ch === '\\') esc = true;
      else if (ch === quote) quote = null;
      continue;
    }
    if (ch === '"' || ch === "'" || ch === '`') quote = ch;
    else if (ch === '(' || ch === '[' || ch === '{') depth += 1;
    else if (ch === ')' || ch === ']' || ch === '}') depth -= 1;
    else if (ch === '+' && depth === 0) {
      parts.push(expr.slice(start, i));
      start = i + 1;
    }
  }
  parts.push(expr.slice(start));
  return parts.map(s => s.trim()).filter(Boolean);
}

function templateLiteral(text, pos) {
  const start = text.indexOf('`', pos);
  if (start < 0) return null;
  let esc = false;
  for (let i = start + 1; i < text.length; i += 1) {
    const ch = text[i];
    if (esc) { esc = false; continue; }
    if (ch === '\\') { esc = true; continue; }
    if (ch === '`') return text.slice(start + 1, i);
  }
  return null;
}

function buildIndex(texts) {
  const globals = {};
  const locals = {};
  Object.keys(texts).forEach((file) => {
    const text = texts[file];
    let m;
    GLOBAL_HEAD_RE.lastIndex = 0;
    while ((m = GLOBAL_HEAD_RE.exec(text)) !== null) {
      const expr = scanExpr(text, m.index + m[0].length);
      if (expr !== null) globals[m[1]] = expr.trim();
    }
    LOCAL_CONST_RE.lastIndex = 0;
    while ((m = LOCAL_CONST_RE.exec(text)) !== null) {
      locals[file + '\u0000' + m[1]] = m[2].trim();
    }
  });
  return { globals, locals };
}

function resolveExpr(expr, file, index, depth) {
  expr = (expr || '').trim();
  if (!expr || depth > 8) return null;
  const parts = splitTopLevelPlus(expr);
  if (parts.length > 1) {
    const out = [];
    for (const part of parts) {
      const piece = resolveExpr(part, file, index, depth + 1);
      if (piece === null) return null;
      out.push(piece);
    }
    return out.join('');
  }
  if (expr.startsWith('`')) return templateLiteral(expr, 0);
  if (expr.startsWith('window.__quantModules.')) {
    const key = expr.slice('window.__quantModules.'.length);
    const target = index.globals[key];
    return target === undefined ? null : resolveExpr(target, file, index, depth + 1);
  }
  if (/^[A-Za-z_$][\w$]*$/.test(expr)) {
    const target = index.locals[file + '\u0000' + expr];
    return target === undefined ? null : resolveExpr(target, file, index, depth + 1);
  }
  return null;
}

function extractTemplate(text, file, index) {
  const tplPos = text.indexOf('template:');
  if (tplPos < 0) return null;
  const m = TPL_EXPR_RE.exec(text.slice(tplPos));
  const expr = m ? m[1] : '';
  const literal = !expr || expr.trim().startsWith('`');
  if (!literal) {
    const resolved = resolveExpr(expr, file, index, 0);
    if (resolved !== null) return resolved;
  }
  return templateLiteral(text, tplPos);
}

function topLevelKeys(body) {
  const parts = [];
  let depth = 0, quote = null, esc = false, start = 0;
  for (let i = 0; i < body.length; i += 1) {
    const ch = body[i];
    if (quote) {
      if (esc) esc = false;
      else if (ch === '\\') esc = true;
      else if (ch === quote) quote = null;
      continue;
    }
    if (ch === '"' || ch === "'" || ch === '`') quote = ch;
    else if (ch === '(' || ch === '[' || ch === '{') depth += 1;
    else if (ch === ')' || ch === ']' || ch === '}') depth -= 1;
    else if (ch === ',' && depth === 0) {
      parts.push(body.slice(start, i));
      start = i + 1;
    }
  }
  parts.push(body.slice(start));
  const keys = [];
  parts.forEach((raw) => {
    const part = raw.trim();
    if (!part) return;
    if (part.startsWith('...')) { keys.push(part); return; }
    const named = /^([A-Za-z_$][\w$]*)\s*:/.exec(part);
    if (named) keys.push(named[1]);
    else if (/^[A-Za-z_$][\w$]*$/.test(part)) keys.push(part);
  });
  return keys;
}

function setupReturnKeys(text) {
  const pos = text.indexOf('setup(');
  if (pos < 0) return [];
  const paren = text.indexOf(')', pos);
  const brace = paren < 0 ? -1 : text.indexOf('{', paren);
  const end = brace < 0 ? -1 : matchBrace(text, brace);
  if (end < 0) return [];
  const body = text.slice(brace + 1, end);
  let last = null, m;
  const re = /\breturn\s*\{/g;
  while ((m = re.exec(body)) !== null) last = m;
  if (!last) return [];
  const objStart = body.indexOf('{', last.index);
  const objEnd = matchBrace(body, objStart);
  if (objEnd < 0) return [];
  return topLevelKeys(body.slice(objStart + 1, objEnd));
}

function propKeys(text, compStart) {
  const region = text.slice(compStart, compStart + 6000);
  const m = PROPS_RE.exec(region);
  if (!m) return [];
  const start = compStart + m.index + m[0].length - 1;
  if (m[1] === '[') {
    const end = region.indexOf(']', m.index);
    return end < 0 ? [] : region.slice(m.index + m[0].length, end)
      .match(/['"]([^'"]+)['"]/g || []).map(s => s.slice(1, -1));
  }
  const end = matchBrace(text, start);
  return end < 0 ? [] : topLevelKeys(text.slice(start + 1, end));
}

// ── 模板根标识符提取（插值 + 指令表达式） ──

function rootIdentifiers(expr, locals) {
  const out = new Set();
  const re = /[A-Za-z_$][\w$]*/g;
  let m;
  while ((m = re.exec(expr)) !== null) {
    const tok = m[0];
    const before = expr.slice(0, m.index).replace(/\s+$/, '');
    if (before.endsWith('.')) continue;                    // obj.prop 中的 prop
    if (BUILTINS.has(tok) || locals.has(tok)) continue;
    out.add(tok);
  }
  return out;
}

function templateIdentifiers(tpl) {
  const refs = new Set();
  const locals = new Set();
  let m;
  MUSTACHE_RE.lastIndex = 0;
  while ((m = MUSTACHE_RE.exec(tpl)) !== null) {
    rootIdentifiers(m[1], locals).forEach(x => refs.add(x));
  }
  ATTR_RE.lastIndex = 0;
  while ((m = ATTR_RE.exec(tpl)) !== null) {
    const name = m[2];
    let expr = m[4];
    if (/^v-for/.test(name)) {
      const fm = /^(?:\(([^)]*)\)|([A-Za-z_$][\w$]*))\s+in\s+([\s\S]+)$/.exec(expr.trim());
      if (fm) {
        const aliases = fm[1] || fm[2] || '';
        aliases.split(',').map(s => s.trim()).filter(Boolean).forEach(x => locals.add(x));
        expr = fm[3];
      }
    }
    if (/^(#|v-slot)/.test(name)) {
      const sm = /\{([^}]*)\}/.exec(expr);
      if (sm) sm[1].split(',').map(s => s.trim().split(':').pop())
        .filter(Boolean).forEach(x => locals.add(x));
      expr = expr.replace(/\{[^}]*\}/g, '');
    }
    rootIdentifiers(expr, locals).forEach(x => refs.add(x));
  }
  return refs;
}

// ── 组件发现与差集 ──

function discover(files, strictAll) {
  const texts = {};
  files.forEach((file) => {
    try { texts[file] = fs.readFileSync(file, 'utf8'); } catch (e) { /* 不可读文件跳过 */ }
  });
  const index = buildIndex(texts);
  let legacyNames = new Set();
  if (!strictAll && fs.existsSync(GOLDEN_FILE)) {
    legacyNames = new Set(Object.keys(JSON.parse(fs.readFileSync(GOLDEN_FILE, 'utf8'))));
  }
  const found = {};
  Object.keys(texts).sort().forEach((file) => {
    const text = texts[file];
    COMPONENT_RE.lastIndex = 0;
    let m;
    while ((m = COMPONENT_RE.exec(text)) !== null) {
      const name = m[1];
      const tpl = extractTemplate(text, file, index) || '';
      const exposed = new Set(setupReturnKeys(text).concat(propKeys(text, m.index)));
      const spread = Array.from(exposed).some(k => k.startsWith('...'));
      const refs = Array.from(templateIdentifiers(tpl)).sort();
      const missing = refs.filter(k => !exposed.has(k));
      found[name] = {
        name,
        file: path.relative(REPO, file).replace(/\\/g, '/'),
        legacy: legacyNames.has(name),
        template_len: tpl.length,
        refs,
        exposed: Array.from(exposed).sort(),
        missing,
        opaque_spread: spread,
      };
    }
  });
  const components = Object.keys(found).sort().map(k => found[k]);
  const warn = [], fail = [];
  components.forEach((c) => {
    if (!c.missing.length) return;
    const item = { name: c.name, file: c.file, missing: c.missing };
    // v7.52 首版：golden 中的历史组件只 WARN 一个版本；新增组件（含 fixture）才 FAIL。
    // --strict 用于后续版本全量转 FAIL；opaque spread 无法静态穷尽，仍按 WARN 处理。
    if (!c.legacy || strictAll) {
      if (c.opaque_spread && !strictAll) warn.push(item);
      else fail.push(item);
    } else {
      warn.push(item);
    }
  });
  return { components, warn, fail };
}

function walk(dir, out) {
  if (!fs.existsSync(dir)) return out;
  fs.readdirSync(dir, { withFileTypes: true }).forEach((ent) => {
    const p = path.join(dir, ent.name);
    if (ent.isDirectory()) {
      if (ent.name === 'node_modules' || ent.name === 'dist' || ent.name === '.git') return;
      walk(p, out);
    } else if (ent.isFile() && ent.name.endsWith('.js')) out.push(p);
  });
  return out;
}

function main(argv) {
  const json = argv.includes('--json');
  const strictAll = argv.includes('--strict');
  const fixtureAt = argv.indexOf('--fixture');
  let result;
  if (fixtureAt >= 0) {
    const files = argv.slice(fixtureAt + 1).filter(a => !a.startsWith('--')).map(a => path.resolve(a));
    if (!files.length) {
      console.error('EXPOSURE_USAGE --fixture <file.js>');
      return 2;
    }
    result = discover(files, true);
  } else {
    result = discover(walk(ROOT, []), strictAll);
  }
  const fileCount = result.components.length;
  const legacyCount = result.components.filter(c => c.legacy).length;
  const payload = {
    count: fileCount,
    legacy_count: legacyCount,
    new_count: fileCount - legacyCount,
    components: result.components.map(c => ({ name: c.name, file: c.file, legacy: c.legacy })),
    warn: result.warn,
    fail: result.fail,
    warnings: result.warn.length,
    failed: result.fail.length,
  };
  if (json) {
    console.log(JSON.stringify(payload, null, 2));
  } else {
    result.warn.forEach(w => console.log('EXPOSURE_WARN ' + w.name + ' :: ' + w.missing.join(', ')));
    result.fail.forEach(f => console.error('EXPOSURE_FAIL ' + f.name + ' :: ' + f.missing.join(', ')));
    console.log('\ncomponents=' + fileCount + ' legacy=' + legacyCount +
      ' new=' + payload.new_count + ' warnings=' + payload.warnings + ' failed=' + payload.failed);
  }
  return payload.failed ? 1 : 0;
}

process.exit(main(process.argv.slice(2)));
