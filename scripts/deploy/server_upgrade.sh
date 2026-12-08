#!/usr/bin/env bash
# 服务器端升级脚本（生产 :8000 / 开发 :8001 通用）
#
# 背景：v7.33.0 上线时发现「部署目录 git HEAD = 7.31.5，但健康检查 version = 7.33.0」。
# 原因是制品为文件覆盖式解包，不移动 git HEAD，导致线上代码无法用 git 反查。
# 本脚本在每次升级后写 DEPLOY_MANIFEST.json，作为线上代码的唯一可信凭据。
#
# 用法（在目标服务器上执行）：
#   bash server_upgrade.sh <制品.tar.gz> <期望版本> [组件名]
#   bash server_upgrade.sh /tmp/qc-update.tar.gz 7.33.0 ops
#   bash server_upgrade.sh /tmp/qc-update.tar.gz 7.33.0 dev
#
# 环境变量（可选）：
#   QC_WS          工作区根目录，默认 /home/evergreen/dsh-workspace
#   QC_GIT_COMMIT  部署来源 commit（本地推送时传入，脚本不猜）
#   QC_GIT_TAG     部署来源 tag
set -euo pipefail

PKG="${1:-}"
EXPECT="${2:-}"
COMP="${3:-ops}"

[ -n "$PKG" ] && [ -f "$PKG" ] || { echo "用法: server_upgrade.sh <制品.tar.gz> <期望版本> [ops|dev]" >&2; exit 2; }
[ -n "$EXPECT" ] || { echo "缺期望版本，拒绝部署（否则无法判定成功/失败）" >&2; exit 2; }

WS="${QC_WS:-/home/evergreen/dsh-workspace}"
DIR="$WS/quant-calendar-$COMP"
[ -d "$DIR" ] || { echo "目标目录不存在: $DIR" >&2; exit 2; }

case "$COMP" in
  ops) UNIT=quant-calendar-ops; PORT=8000 ;;
  dev) UNIT=quant-calendar-dev; PORT=8001 ;;
  *) echo "未知组件: $COMP（只支持 ops|dev）" >&2; exit 2 ;;
esac

TS=$(date +%Y%m%d-%H%M%S)
BK="$WS/quant-calendar-archive/pre-$TS-$COMP"
export XDG_RUNTIME_DIR="/run/user/$(id -u)"

echo "[1/6] 备份 $COMP → $BK"
mkdir -p "$BK"
tar -C "$DIR" -cf - --exclude=data --exclude=.venv --exclude=.git . 2>/dev/null \
  | tar -C "$BK" -xf - || true
echo "      备份大小: $(du -sh "$BK" | cut -f1)"

echo "[2/6] 记录旧版本"
OLD_VERSION=$(grep -oE 'APP_VERSION = "[0-9]+\.[0-9]+\.[0-9]+"' "$DIR/backend/main_new.py" 2>/dev/null \
  | head -1 | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' || echo "unknown")
echo "      旧版本: $OLD_VERSION"

echo "[3/6] 解包 $PKG → $DIR"
rm -rf "$DIR/frontend/dist"
tar -xzf "$PKG" -C "$DIR"

echo "[4/6] 重启 $UNIT"
systemctl --user restart "$UNIT"

echo "[5/6] 健康检查（:${PORT}）"
HEALTH=/tmp/qc_health_${COMP}.json
rm -f "$HEALTH"
for _ in $(seq 1 20); do
  sleep 2
  if curl -fsS --max-time 3 "http://127.0.0.1:${PORT}/api/health" -o "$HEALTH" 2>/dev/null; then
    break
  fi
done
cat "$HEALTH" 2>/dev/null | head -c 400 || true
echo

echo "[6/6] 版本校验与清单"
V=$(python3 -c "import json;print(json.load(open('$HEALTH')).get('version',''))" 2>/dev/null || echo "")
echo "      health version=$V expect=$EXPECT"
if [ -n "$EXPECT" ] && [ "$V" != "$EXPECT" ]; then
  echo "[FAIL] 版本不一致，回滚"
  tar -C "$BK" -cf - . 2>/dev/null | tar -C "$DIR" -xf - || true
  systemctl --user restart "$UNIT"
  sleep 5
  curl -fsS --max-time 3 "http://127.0.0.1:${PORT}/api/health" | head -c 200 || true
  exit 1
fi

PKG_SHA=$(sha256sum "$PKG" | cut -d' ' -f1)
PKG_SIZE=$(stat -c %s "$PKG" 2>/dev/null || echo 0)
NOW=$(date +%Y-%m-%dT%H:%M:%S%:z)

cat > "$DIR/DEPLOY_MANIFEST.json" <<JSON
{
  "app": "quant-calendar",
  "component": "$COMP",
  "unit": "$UNIT",
  "port": $PORT,
  "version": "$V",
  "previous_version": "$OLD_VERSION",
  "git_commit": "${QC_GIT_COMMIT:-unknown}",
  "git_tag": "${QC_GIT_TAG:-unknown}",
  "deployed_at": "$NOW",
  "deployed_by": "$(id -un)",
  "package_sha256": "$PKG_SHA",
  "package_size": $PKG_SIZE,
  "backup_dir": "$BK",
  "health_ok": true,
  "note": "覆盖式解包部署：本目录 .git HEAD 不代表线上代码，线上版本以本清单为准"
}
JSON

echo "      清单: $DIR/DEPLOY_MANIFEST.json"
echo "[OK] $COMP 部署完成 version=$V，备份在 $BK"
