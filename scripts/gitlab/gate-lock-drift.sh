#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_lib.sh"
cd "$QC_CI_ROOT"

# 依赖锁漂移校验：比对「requirements.in 闭包」与「锁文件」的包集合，不比对版本号。
#   · 版本号对比会把上游新发补丁（如 lxml 6.2.0→6.2.1）误判为漂移，导致流水线随 PyPI 发版随机变红；
#   · 以锁文件自身为约束（-c）再解析：版本保持与锁一致，若 requirements.in 的约束与锁冲突，uv 直接报错；
#   · 只比对包名集合：requirements.in 新增/删除依赖、或锁里残留已不需要的包，都会改变集合并被检出。
# 结论：真正的「改了 requirements.in 忘记重新生成锁」仍会失败，上游发版不再误报。
qc_log "requirements.lock / requirements-dev.lock 漂移校验"
qc_require uv
# 必须先删旧临时文件：uv pip compile 会把已存在的 -o 目标当作约束，
# 复用 /tmp 旧文件会导致门禁"假通过"（本地绿、CI 红）。
rm -f /tmp/qc-check-runtime.lock /tmp/qc-check-dev.lock

lock_names() { grep -oE '^[A-Za-z0-9_.-]+==' "$1" | sed 's/==$//' | sort -u; }

uv pip compile --universal --python-version 3.11 -c requirements.lock \
    --no-header --no-annotate requirements.in -o /tmp/qc-check-runtime.lock
diff -u <(lock_names requirements.lock) <(lock_names /tmp/qc-check-runtime.lock)

uv pip compile --universal --python-version 3.11 -c requirements.lock \
    --no-header --no-annotate requirements-dev.in -o /tmp/qc-check-dev.lock
diff -u <(lock_names requirements-dev.lock) <(lock_names /tmp/qc-check-dev.lock)

echo "依赖锁无漂移"
