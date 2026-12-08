#!/usr/bin/env bash
# v7.25 FR-10: 制品部署（GitLab manual deploy 调用）。
# 用法: QC_DEPLOY_DIR=/srv/quant-calendar bash scripts/deploy/deploy.sh <制品.tar.gz>
set -euo pipefail

PKG="${1:-}"
[ -n "$PKG" ] && [ -f "$PKG" ] || { echo "用法: deploy.sh <制品.tar.gz>" >&2; exit 2; }
DEST="${QC_DEPLOY_DIR:-}"
[ -n "$DEST" ] || { echo "未设置 QC_DEPLOY_DIR，拒绝部署" >&2; exit 2; }
HEALTH_URL="${QC_HEALTH_URL:-http://127.0.0.1:${QC_HEALTH_PORT:-8000}/api/health}"

mkdir -p "$DEST"
BACKUP="$DEST/.rollback/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP"
if [ -d "$DEST/app" ]; then
  echo "[deploy] 备份当前版本 → $BACKUP"
  tar -C "$DEST/app" -cf - . 2>/dev/null | tar -C "$BACKUP" -xf - || true
fi

echo "[deploy] 解包 $PKG（排除 .env / data / .venv）"
tar -xzf "$PKG" -C "$DEST" --exclude='.env' --exclude='data/*' --exclude='.venv/*'

if [ -d "$DEST/app/backend" ]; then
  echo "[deploy] 数据库迁移/初始化"
  ( cd "$DEST/app" && (python -m alembic upgrade head 2>/dev/null || \
      python -c 'import sys; sys.path.insert(0,"backend"); import db; db.init_db()') )
fi

echo "[deploy] 健康检查 $HEALTH_URL"
if ! curl -fsS --max-time 10 "$HEALTH_URL" >/dev/null; then
  echo "[deploy] 健康检查失败，执行回滚" >&2
  bash "$(dirname "$0")/rollback.sh" "$BACKUP"
  exit 1
fi

# v7.33.0: 写部署清单。制品为覆盖式解包，目录 .git HEAD 不随部署移动，
# 不落清单就无法回答「线上跑的是哪个 commit」。
PKG_SHA=$(sha256sum "$PKG" | cut -d' ' -f1)
cat > "$DEST/DEPLOY_MANIFEST.json" <<JSON
{
  "app": "quant-calendar",
  "component": "ci-manual",
  "version": "${CI_COMMIT_TAG:-${CI_COMMIT_SHORT_SHA:-unknown}}",
  "git_commit": "${CI_COMMIT_SHA:-unknown}",
  "git_ref": "${CI_COMMIT_REF_NAME:-unknown}",
  "pipeline_id": "${CI_PIPELINE_ID:-unknown}",
  "deployed_at": "$(date +%Y-%m-%dT%H:%M:%S%:z)",
  "deployed_by": "gitlab-ci:${GITLAB_USER_LOGIN:-runner}",
  "package_sha256": "$PKG_SHA",
  "backup_dir": "$BACKUP",
  "note": "覆盖式解包部署：本目录 .git HEAD 不代表线上代码，线上版本以本清单为准"
}
JSON

echo "[deploy] 完成: $PKG（清单 $DEST/DEPLOY_MANIFEST.json）"
