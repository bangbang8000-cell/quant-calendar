#!/usr/bin/env bash
# qc-service.sh — QuantCalendar 双端服务启停标准化脚本 (版本化入库)
# VERSION: 1.0.0   (v7.55 FR-755-O02; 语义来源: 远端 ~/bin/qc-service.sh + docs/RUNBOOK.md 场景1/3)
# 用法:
#   qc-service.sh <dev|ops> <start|stop|restart|status>
#   qc-service.sh --version
# 端口约定: dev=8001, ops=8000 (可用 QC_PORT_DEV / QC_PORT_OPS 覆盖)
# 目录约定: dev=/home/evergreen/dsh-workspace/quant-calendar-dev
#           ops=/home/evergreen/dsh-workspace/quant-calendar-ops (可用 QC_DIR_DEV / QC_DIR_OPS 覆盖)
# 说明: 本脚本是远端脚本的仓库版本化基线, 只做本地进程启停与健康检查; 不改远端、不涉及 systemd。
set -euo pipefail

QC_SERVICE_VERSION="1.0.0"

usage() {
  cat <<'EOF'
用法: qc-service.sh <dev|ops> <start|stop|restart|status>
      qc-service.sh --version
EOF
}

if [[ "${1:-}" == "--version" ]]; then
  echo "qc-service.sh ${QC_SERVICE_VERSION}"
  exit 0
fi

if [[ $# -lt 2 ]]; then
  usage
  exit 2
fi

COMP="$1"
ACTION="$2"
case "$COMP" in
  dev) PORT="${QC_PORT_DEV:-8001}"; DIR="${QC_DIR_DEV:-/home/evergreen/dsh-workspace/quant-calendar-dev}" ;;
  ops) PORT="${QC_PORT_OPS:-8000}"; DIR="${QC_DIR_OPS:-/home/evergreen/dsh-workspace/quant-calendar-ops}" ;;
  *) usage; exit 2 ;;
esac

PY="${QC_PYTHON:-python3}"
LOG="${DIR}/logs/qc-service.log"
HEALTH_URL="http://127.0.0.1:${PORT}/api/health"

find_pids() {
  # 按端口定位 PID (最稳: 避免 pgrep -f 相对路径匹配到脚本自身)
  if command -v ss >/dev/null 2>&1; then
    { ss -ltnp 2>/dev/null | awk -v p=":${PORT}" '$4 ~ p"$" {print $NF}' \
      | grep -o 'pid=[0-9]*' | cut -d= -f2 | sort -u; } || true
  elif command -v lsof >/dev/null 2>&1; then
    lsof -tiTCP:"${PORT}" -sTCP:LISTEN 2>/dev/null || true
  else
    true
  fi
}

health_check() {
  if command -v curl >/dev/null 2>&1; then
    curl -fsS --max-time 3 "$HEALTH_URL" 2>/dev/null || true
  else
    "$PY" -c 'import sys,urllib.request
try:
    print(urllib.request.urlopen(sys.argv[1], timeout=3).read().decode("utf-8"))
except Exception:
    pass' "$HEALTH_URL" 2>/dev/null || true
  fi
}

do_status() {
  local pids
  pids="$(find_pids | tr '\n' ' ' | sed 's/ $//')"
  if [[ -z "$pids" ]]; then
    echo "[qc-service] ${COMP} 未运行 (port=${PORT})"
    return 1
  fi
  echo "[qc-service] ${COMP} 运行中 pid=${pids} port=${PORT}"
  local h
  h="$(health_check)"
  if [[ -n "$h" ]]; then
    echo "[qc-service] health: ${h}"
  else
    echo "[qc-service] health: 无响应 (${HEALTH_URL})"
    return 1
  fi
}

do_start() {
  if [[ -n "$(find_pids)" ]]; then
    echo "[qc-service] ${COMP} 已在运行 (port=${PORT})"
    return 0
  fi
  mkdir -p "${DIR}/logs"
  ( cd "$DIR" && PORT="$PORT" nohup "$PY" -m backend.main_new >> "$LOG" 2>&1 & )
  echo "[qc-service] ${COMP} 启动中 (port=${PORT}, log=${LOG})"
}

do_stop() {
  local pids
  pids="$(find_pids)"
  if [[ -z "$pids" ]]; then
    echo "[qc-service] ${COMP} 未运行 (port=${PORT})"
    return 0
  fi
  echo "$pids" | xargs -r kill
  sleep 1
  pids="$(find_pids)"
  if [[ -n "$pids" ]]; then
    echo "$pids" | xargs -r kill -9
  fi
  echo "[qc-service] ${COMP} 已停止 (port=${PORT})"
}

case "$ACTION" in
  start) do_start ;;
  stop) do_stop ;;
  restart) do_stop; sleep 1; do_start ;;
  status) do_status ;;
  *) usage; exit 2 ;;
esac
