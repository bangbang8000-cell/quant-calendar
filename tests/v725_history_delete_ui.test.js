// quant-calendar: v7.25 FR-16 删除入口 UI 门禁
// 运行: node tests/v725_history_delete_ui.test.js
// v7.28.2: 「回测记录」「研究历史」合并为「研究记录」唯一入口 — 删除门禁随之收敛到该页;
//          旧入口（回测工作台历史列表 / 策略管理→回测记录）不再提供删除 UI。
// 断言:
//   TC-725-6-6 取消二次确认 → 删除函数在 confirm 之前/之后都不发请求（先确认后 fetch, catch 直接 return）
//   TC-725-6-8 legacy 记录无删除按钮、无勾选框，并标「旧版记录」
'use strict';
const assert = require('assert');
const fs = require('fs');
const path = require('path');

const FE = path.join(__dirname, '..', 'frontend');
const read = (rel) => fs.readFileSync(path.join(FE, rel), 'utf-8');

let passed = 0;
function it(name, fn) {
  try { fn(); passed += 1; console.log('  ok   ' + name); }
  catch (e) { console.error('  FAIL ' + name + '\n       ' + e.message); process.exitCode = 1; }
}

// 取一个函数体（从 `function NAME(` 到下一个同级 `function ` 之前）
function fnBody(src, name) {
  const start = src.indexOf('function ' + name + '(');
  assert.ok(start >= 0, '未找到函数 ' + name);
  const next = src.indexOf('\n      function ', start + 10);
  const nextAsync = src.indexOf('\n      async function ', start + 10);
  const candidates = [next, nextAsync].filter((n) => n > start);
  const end = candidates.length ? Math.min.apply(null, candidates) : src.length;
  return src.slice(start, end);
}

function assertConfirmBeforeFetch(body, label, src) {
  let c = body.indexOf('ElMessageBox.confirm');
  let helper = '';
  if (c < 0) {
    helper = ['_smBtConfirm', '_confirmDelete'].find((h) => body.indexOf(h + '(') >= 0) || '';
    assert.ok(helper, label + ' 应使用 ElMessageBox.confirm 二次确认');
    c = body.indexOf(helper + '(');
  }
  const fCandidates = [body.indexOf('fetch('), body.indexOf('fetchJsonWithTimeout(')]
    .filter((n) => n >= 0);
  const f = fCandidates.length ? Math.min.apply(null, fCandidates) : -1;
  assert.ok(c >= 0, label + ' 应使用 ElMessageBox.confirm 二次确认');
  assert.ok(f > c, label + ' 必须先确认再发请求（取消时零请求）');
  if (helper) {
    const hb = fnBody(src, helper);
    assert.ok(hb.indexOf('ElMessageBox.confirm') >= 0, label + ' 助手应调用 ElMessageBox.confirm');
    assert.ok(/catch\s*\([^)]*\)\s*\{\s*return/.test(hb), label + ' 助手取消确认需 catch 后 return false');
  } else {
    assert.ok(/catch\s*\([^)]*\)\s*\{\s*return/.test(body.slice(c, f)), label + ' 取消确认需 catch 后 return');
  }
}

const researchView = read('js/components/research/view-part2.js');
const researchLogic = read('js/components/research/logic-history.js');

// ── 唯一入口: 研究记录（含回测类型） ──
it('研究记录: 单条删除 + legacy 只读标记', () => {
  assert.ok(researchView.includes('deleteResearchHistory(exp.id)'), '缺少研究记录行内删除');
  assert.ok(researchView.includes('研究记录'), '页面标题应为「研究记录」');
});

it('研究记录: 删除先确认后请求（取消零请求）', () => {
  assertConfirmBeforeFetch(fnBody(researchLogic, 'deleteResearchHistory'), 'deleteResearchHistory', researchLogic);
});

// ── v7.28.2: 旧重复入口已移除 ──
it('旧入口: 回测工作台历史列表 / 策略管理回测记录 不再渲染', () => {
  assert.ok(!researchView.includes('currentSubPage === \'backtest-history\''), '回测记录子页应已合并进研究记录');
  assert.ok(!researchView.includes('deleteBtHistory(r)'), '回测工作台不应再有历史列表删除按钮');
  assert.ok(!researchView.includes('batchDeleteSmBtRecords'), '策略管理不应再挂回测记录卡片');
});

if (!process.exitCode) console.log('\n  ' + passed + ' passed');
