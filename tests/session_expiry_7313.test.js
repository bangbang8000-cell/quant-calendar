// v7.31.3 (AC-1.4): 会话有效期判定纯函数 Node 断言 (由 test_login_remember_7313.py 调用)
// 目的: 过期令牌不应让主界面先渲染再被 401 踢出（会闪一下才回登录页）。
'use strict';
const assert = require('assert');
const path = require('path');
const core = require(path.join(__dirname, '..', 'frontend', 'js', 'core.js'));

const { isSessionExpired } = core;

// ① 已过期：到期时刻早于现在 → true
assert.strictEqual(isSessionExpired(1000, 1000 * 1000 + 1), true, '过期应判 true');
// ② 边界：恰好等于现在 → 视为已过期（<=）
assert.strictEqual(isSessionExpired(1000, 1000 * 1000), true, '恰好到期应判过期');
// ③ 未过期：还有 1 秒 → false
assert.strictEqual(isSessionExpired(1000, 1000 * 1000 - 1000), false, '未到期应判 false');
// ④ 7 天令牌：从现在起 7 天 → 未过期
const nowMs = Date.now();
const sevenDaysSec = Math.floor(nowMs / 1000) + 7 * 24 * 3600;
assert.strictEqual(isSessionExpired(sevenDaysSec, nowMs), false, '7 天令牌当前不应判过期');
// ⑤ 无记录（null / 空串 / 0 / 非数字）→ 一律 false，交服务端 401 兜底
assert.strictEqual(isSessionExpired(null, nowMs), false, 'null 应回退服务端判定');
assert.strictEqual(isSessionExpired('', nowMs), false, '空串应回退服务端判定');
assert.strictEqual(isSessionExpired(0, nowMs), false, '0 应回退服务端判定');
assert.strictEqual(isSessionExpired('abc', nowMs), false, '非数字应回退服务端判定');
// ⑥ 字符串形态（localStorage 取值就是字符串）也要正确
assert.strictEqual(isSessionExpired(String(1000), 1000 * 1000 + 1), true, '字符串过期应判 true');

console.log('session expiry assertions passed');
