#!/usr/bin/env bash
set -euo pipefail
# v7.31.4 (2026-12-08): 消除「同一门禁两套实现」的双源漂移。
#
# 事故：GitHub 跑本文件（scripts/ci），GitLab 跑 scripts/gitlab/gate-lock-drift.sh。
#   · scripts/ci 版：整文件逐行 diff（含版本号），上游发一个 patch（akshare 1.20.74→1.20.75）就红；
#   · scripts/gitlab 版：只比对包名集合 + 以锁文件为约束（v7.31.1 修的就是这类随机红）。
# 结果：同一个 commit，GitLab 342/343 全绿、GitHub layer1 红，且红的原因与产品改动无关。
#
# 现改为单一来源：逻辑只在 scripts/gitlab/gate-lock-drift.sh 里，本文件只做转发。
# 以后调门禁口径请改 gitlab 版，两平台自动一致。
exec bash "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/gitlab/gate-lock-drift.sh"
