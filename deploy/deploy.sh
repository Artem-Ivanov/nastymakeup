#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

env_value() {
  local name="$1"
  sed -n "s/^${name}=//p" .env | tail -n 1
}

log() {
  printf '\n[%s] %s\n' "$(date '+%H:%M:%S')" "$1"
}

on_error() {
  local exit_code=$?
  printf '\nРазвёртывание остановлено с кодом %s. Состояние сервисов:\n' "$exit_code" >&2
  docker compose ps >&2 || true
  exit "$exit_code"
}
trap on_error ERR

wait_for_health() {
  local scheme="$1"
  local port="$2"
  local domain="$3"
  local attempts=30

  for ((attempt = 1; attempt <= attempts; attempt++)); do
    if [[ "$scheme" == "https" && "$letsencrypt_staging" != "true" ]]; then
      health_command=(
        curl -fsS
        --resolve "${domain}:${port}:127.0.0.1"
        "https://${domain}:${port}/api/health/ready"
      )
    else
      health_command=(
        curl -kfsS
        -H "Host: $domain"
        "$scheme://127.0.0.1:$port/api/health/ready"
      )
    fi
    if "${health_command[@]}" >/dev/null; then
      return 0
    fi
    sleep 2
  done

  printf 'Сервис не прошёл health-check за %s попыток.\n' "$attempts" >&2
  return 1
}

has_certificate() {
  docker compose run --rm --no-deps --entrypoint sh frontend \
    -c 'test -f "/etc/letsencrypt/live/$1/fullchain.pem" && test -f "/etc/letsencrypt/live/$1/privkey.pem"' \
    sh "$1" >/dev/null 2>&1
}

"$ROOT_DIR/deploy/check-env.sh"

command -v docker >/dev/null 2>&1 || {
  printf 'Docker не установлен.\n' >&2
  exit 1
}
docker compose version >/dev/null
command -v curl >/dev/null 2>&1 || {
  printf 'curl не установлен.\n' >&2
  exit 1
}

if [[ ! -r /etc/os-release ]]; then
  printf 'Не удалось определить операционную систему; требуется Ubuntu Server.\n' >&2
  exit 1
fi
# shellcheck disable=SC1091
. /etc/os-release
if [[ "${ID:-}" != "ubuntu" ]]; then
  printf 'Неподдерживаемая ОС: требуется Ubuntu Server.\n' >&2
  exit 1
fi

domain="$(env_value DOMAIN)"
expected_server_ips="$(env_value EXPECTED_SERVER_IPS)"
email="$(env_value LETSENCRYPT_EMAIL)"
deploy_mode="$(env_value DEPLOY_MODE)"
letsencrypt_staging="$(env_value LETSENCRYPT_STAGING)"
http_port="$(env_value HTTP_PORT)"
https_port="$(env_value HTTPS_PORT)"
http_port="${http_port:-80}"
https_port="${https_port:-443}"

dns_addresses="$(getent ahosts "$domain" 2>/dev/null | awk '{print $1}' | sort -u)"
if [[ -z "$dns_addresses" ]]; then
  printf 'DNS домена %s ещё не содержит доступной A/AAAA-записи.\n' "$domain" >&2
  exit 1
fi

IFS=',' read -r -a expected_addresses <<< "$expected_server_ips"
for resolved_address in $dns_addresses; do
  address_is_expected=false
  for expected_address in "${expected_addresses[@]}"; do
    if [[ "$resolved_address" == "$expected_address" ]]; then
      address_is_expected=true
      break
    fi
  done
  if [[ "$address_is_expected" != "true" ]]; then
    printf 'DNS домена содержит адрес, отсутствующий в EXPECTED_SERVER_IPS.\n' >&2
    exit 1
  fi
done
for expected_address in "${expected_addresses[@]}"; do
  if ! grep -Fxq "$expected_address" <<< "$dns_addresses"; then
    printf 'Адрес из EXPECTED_SERVER_IPS отсутствует в DNS домена.\n' >&2
    exit 1
  fi
done

if command -v ss >/dev/null 2>&1 && [[ -z "$(docker compose ps -q frontend 2>/dev/null)" ]]; then
  if ss -ltn | awk '{print $4}' | grep -Eq ":(${http_port}|${https_port})$"; then
    printf 'Порт %s или %s уже занят другим процессом.\n' \
      "$http_port" "$https_port" >&2
    exit 1
  fi
fi

if command -v ufw >/dev/null 2>&1 && ufw status | grep -q '^Status: active'; then
  ufw_rules="$(ufw status)"
  for port in "$http_port" "$https_port"; do
    profile_pattern='Nginx Full'
    if [[ "$port" == "80" ]]; then
      profile_pattern='Nginx Full|Nginx HTTP'
    elif [[ "$port" == "443" ]]; then
      profile_pattern='Nginx Full|Nginx HTTPS'
    fi
    if ! grep -Eq "^(${port}/tcp|${profile_pattern})[[:space:]]+ALLOW" <<< "$ufw_rules"; then
      printf 'UFW активен, но для %s/tcp не найдено разрешающее правило.\n' "$port" >&2
      exit 1
    fi
  done
fi

if [[ "$deploy_mode" == "build" ]]; then
  log 'Сборка backend и frontend образов'
  docker compose build backend frontend
else
  log 'Загрузка образов из registry'
  docker compose --profile tools pull db backend frontend certbot certbot-renew
fi

log 'Запуск PostgreSQL'
docker compose up -d db

log 'Применение миграций'
docker compose run --rm migrate

log 'Создание тестового пользователя при его отсутствии'
docker compose run --rm seed

log 'Запуск backend'
docker compose up -d backend

log 'Запуск frontend в HTTP-режиме для ACME'
TLS_ENABLED=false docker compose up -d --force-recreate frontend
wait_for_health http "$http_port" "$domain"

if has_certificate "$domain"; then
  log 'Проверка продления существующего TLS-сертификата'
  docker compose run --rm certbot renew \
    --webroot --webroot-path /var/www/certbot --quiet
else
  log 'Получение TLS-сертификата Let's Encrypt'
  certbot_args=(
    certonly
    --webroot
    --webroot-path /var/www/certbot
    --email "$email"
    --agree-tos
    --no-eff-email
    --non-interactive
    --cert-name "$domain"
    -d "$domain"
  )
  if [[ "$letsencrypt_staging" == "true" ]]; then
    certbot_args+=(--staging)
  fi
  docker compose run --rm certbot "${certbot_args[@]}"
fi

log 'Переключение frontend на HTTPS'
TLS_ENABLED=auto docker compose up -d --force-recreate frontend
wait_for_health https "$https_port" "$domain"

log 'Запуск автоматического продления сертификатов'
docker compose up -d certbot-renew

log 'Развёртывание завершено'
docker compose ps
printf '\nСайт доступен по адресу: https://%s\n' "$domain"
