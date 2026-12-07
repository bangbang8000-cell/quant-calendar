#!/usr/bin/env node
/**
 * v7.31 (FR-B2): 业务模板静态校验门禁（按真实装配顺序）。
 *
 * 为什么需要：本项目业务页模板是「字符串」，由 Vue 运行时编译器解析。
 * vite build 只打包模块、不编译这些字符串 —— 标签不配平照样构建成功、线上白屏。
 *
 * 关键约束：view 被拆成 part1/part1b/part2/part2b 多段，必须按 view.js 的
 * 拼接顺序合成后再编译，单独编译片段必然误报「缺闭合标签」。
 *
 * 用法:
 *   node scripts/validate_templates_731.js            # 人类可读
 *   node scripts/validate_templates_731.js --json f   # 机器可读 + 落盘
 *   node scripts/validate_templates_731.js --strict   # 有错误 exit 1
 */
const fs = require('fs');
const path = require('path');
const { parse } = require('@vue/compiler-dom');

const ROOT = path.resolve(__dirname, '..');
const SCAN_DIRS = ['js/components', 'js'];
const EXCLUDE = ['node_modules', 'dist', 'lib', 'static'];

function walk(dir, out = []) {
  if (!fs.existsSync(dir)) return out;
  for (const name of fs.readdirSync(dir)) {
    const full = path.join(dir, name);
    const st = fs.statSync(full);
    if (st.isDirectory()) {
      if (EXCLUDE.includes(name)) continue;
      walk(full, out);
    } else if (name.endsWith('.js')) {
      out.push(full);
    }
  }
  return out;
}

/** 从源码里取 `window.__quantModules.<mod>.<part> = ` ... `;` 的模板体 */
function grabAssigned(text, mod, part) {
  const re = new RegExp(
    'window\\.__quantModules\\.' + mod + '\\.' + part + '\\s*=\\s*`([\\s\\S]*?)`\\s*;'
  );
  const m = text.match(re);
  return m ? m[1] : null;
}

/** 抽取独立组件的 template: `...` */
function grabComponentTemplate(text) {
  const re = /template:\s*`([\s\S]*?)`\s*,?\s*\n/;
  const m = text.match(re);
  return m ? m[1] : null;
}

function parseAssembly(viewFile, text) {
  // window.__quantModules.<mod>.view = part1 + part1b + part2 ...
  const re = /window\.__quantModules\.(\w+)\.view\s*=\s*([^;]+);/;
  const m = text.match(re);
  if (!m) return null;
  const mod = m[1];
  const parts = [];
  const pre = /window\.__quantModules\.\w+\.(\w+)/g;
  let pm;
  while ((pm = pre.exec(m[2])) !== null) parts.push(pm[1]);
  return { mod, parts };
}

function check(tpl) {
  const errors = [];
  try {
    const ast = parse(tpl, { onError: (e) => errors.push(e.message) });
    if (!ast.children || !ast.children.length) errors.push('empty root');
  } catch (e) {
    errors.push(String((e && e.message) || e));
  }
  return errors;
}

function main() {
  const args = process.argv.slice(2);
  const strict = args.includes('--strict');
  const jsonIdx = args.indexOf('--json');
  const jsonOut = jsonIdx >= 0 ? args[jsonIdx + 1] : '';

  const files = [];
  const seenFiles = new Set();
  for (const d of SCAN_DIRS) {
    for (const f of walk(path.join(ROOT, d), [])) {
      if (seenFiles.has(f)) continue;
      seenFiles.add(f);
      files.push(f);
    }
  }

  const results = [];
  let totalTemplates = 0;
  let totalErrors = 0;
  const assembled = new Set();

  // 1) 先处理多片段装配的页面模板
  for (const file of files) {
    if (path.basename(file) !== 'view.js') continue;
    const text = fs.readFileSync(file, 'utf8');
    const asm = parseAssembly(file, text);
    if (!asm) continue;
    const dir = path.dirname(file);
    const chunks = [];
    for (const part of asm.parts) {
      let body = null;
      for (const cand of fs.readdirSync(dir)) {
        if (!cand.endsWith('.js') || cand === 'view.js') continue;
        body = grabAssigned(fs.readFileSync(path.join(dir, cand), 'utf8'), asm.mod, part);
        if (body !== null) break;
      }
      if (body === null) {
        results.push({
          file: path.relative(ROOT, file).replace(/\\/g, '/'),
          index: 0,
          errors: ['missing fragment: ' + asm.mod + '.' + part],
        });
        totalErrors += 1;
        continue;
      }
      chunks.push(body);
    }
    totalTemplates += 1;
    assembled.add(path.join(dir, asm.parts[0] + '.js'));
    const errors = check(chunks.join(''));
    if (errors.length) {
      totalErrors += errors.length;
      results.push({ file: path.relative(ROOT, file).replace(/\\/g, '/'), index: 0, errors });
    }
  }

  // 2) 独立组件模板
  for (const file of files) {
    const base = path.basename(file);
    if (base === 'view.js') continue;
    const text = fs.readFileSync(file, 'utf8');
    const tpl = grabComponentTemplate(text);
    if (!tpl || !tpl.includes('<') || !tpl.includes('>')) continue;
    // 跳过片段文件（其模板体是 window.__quantModules.x.partN，已在上面合并校验）
    if (/window\.__quantModules\.\w+\.part/.test(text) && base.startsWith('view-part')) continue;
    totalTemplates += 1;
    const errors = check(tpl);
    if (errors.length) {
      totalErrors += errors.length;
      results.push({ file: path.relative(ROOT, file).replace(/\\/g, '/'), index: 0, errors });
    }
  }

  const report = { templates: totalTemplates, errors: totalErrors, failures: results };
  if (jsonOut) {
    fs.mkdirSync(path.dirname(path.resolve(ROOT, jsonOut)), { recursive: true });
    fs.writeFileSync(path.resolve(ROOT, jsonOut), JSON.stringify(report, null, 2), 'utf8');
  }

  console.log('模板静态校验：%d 个模板（含装配后整体），%d 处错误', totalTemplates, totalErrors);
  for (const f of results) {
    console.log('  ✗ %s', f.file);
    for (const e of f.errors.slice(0, 5)) console.log('      %s', e);
  }
  console.log('结论: %s', totalErrors ? 'FAIL' : 'PASS');
  if (strict && totalErrors) process.exit(1);
}

main();
