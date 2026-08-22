#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${NASTYMAKEUP_ENV_FILE:-$ROOT_DIR/.env}"

fail() {
  printf 'Ошибка конфигурации: %s\n' "$1" >&2
  exit 1
}

env_value() {
  local name="$1"
  sed -n "s/^${name}=//p" "$ENV_FILE" | tail -n 1
}

require_value() {
  local name="$1"
  local value
  value="$(env_value "$name")"
  [[ -n "$value" ]] || fail "переменная $name не задана"
  [[ "$value" != *replace-with* ]] || fail "для $name оставлено шаблонное значение"
}

[[ -f "$ENV_FILE" ]] || fail "файл .env не найден; скопируйте .env.example в .env"

required=(
  DOMAIN
  EXPECTED_SERVER_IPS
  LETSENCRYPT_EMAIL
  POSTGRES_DB
  POSTGRES_USER
  POSTGRES_PASSWORD
  DATABASE_URL
  JWT_SECRET
  COOKIE_SECURE
  TEST_USER_EMAIL
  TEST_USER_PASSWORD
  DEPLOY_MODE
  BACKEND_IMAGE
  FRONTEND_IMAGE
)

for name in "${required[@]}"; do
  require_value "$name"
done

domain="$(env_value DOMAIN)"
email="$(env_value LETSENCRYPT_EMAIL)"
deploy_mode="$(env_value DEPLOY_MODE)"
jwt_secret="$(env_value JWT_SECRET)"
http_port="$(env_value HTTP_PORT)"
https_port="$(env_value HTTPS_PORT)"
cookie_secure="$(env_value COOKIE_SECURE)"

[[ "$domain" =~ ^([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}$ ]] || fail "DOMAIN имеет неверный формат"
[[ "$email" =~ ^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$ ]] || fail "LETSENCRYPT_EMAIL имеет неверный формат"
[[ ${#jwt_secret} -ge 32 ]] || fail "JWT_SECRET должен содержать не менее 32 символов"
[[ "$deploy_mode" == "build" || "$deploy_mode" == "pull" ]] || fail "DEPLOY_MODE должен быть build или pull"
[[ "${http_port:-80}" == "80" ]] || fail "для Let's Encrypt HTTP_PORT должен быть 80"
[[ "${https_port:-443}" == "443" ]] || fail "production HTTPS_PORT должен быть 443"
[[ "$cookie_secure" == "true" ]] || fail "в production COOKIE_SECURE должен быть true"

if [[ "$deploy_mode" == "pull" ]]; then
  [[ "$(env_value BACKEND_IMAGE)" != *:local ]] || fail "для pull укажите registry-образ BACKEND_IMAGE"
  [[ "$(env_value FRONTEND_IMAGE)" != *:local ]] || fail "для pull укажите registry-образ FRONTEND_IMAGE"
fi

printf 'Конфигурация .env корректна.\n'
