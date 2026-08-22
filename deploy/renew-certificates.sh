#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

"$ROOT_DIR/deploy/check-env.sh" >/dev/null
docker compose run --rm certbot renew --webroot --webroot-path /var/www/certbot --quiet
docker compose exec frontend nginx -t
docker compose exec frontend nginx -s reload
