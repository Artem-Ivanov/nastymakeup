#!/bin/sh
set -eu

certificate_exists() {
  [ -f "/etc/letsencrypt/live/${DOMAIN}/fullchain.pem" ] &&
    [ -f "/etc/letsencrypt/live/${DOMAIN}/privkey.pem" ]
}

tls_enabled="${TLS_ENABLED:-auto}"
if [ "$tls_enabled" = "auto" ]; then
  if certificate_exists; then
    tls_enabled=true
  else
    tls_enabled=false
  fi
fi

if [ "$tls_enabled" = "true" ]; then
  template=/etc/nastymakeup/https.conf.template
else
  template=/etc/nastymakeup/http.conf.template
fi

envsubst '${DOMAIN}' < "$template" > /etc/nginx/conf.d/default.conf

if [ "$tls_enabled" != "true" ]; then
  exec nginx -g 'daemon off;'
fi

reload_interval="${CERT_RELOAD_INTERVAL_SECONDS:-3600}"
case "$reload_interval" in
  '' | *[!0-9]*) reload_interval=3600 ;;
esac
if [ "$reload_interval" -lt 60 ]; then
  reload_interval=3600
fi

certificate_version() {
  stat -c '%Y:%s' "/etc/letsencrypt/live/${DOMAIN}/fullchain.pem" 2>/dev/null || printf 'missing'
}

watch_certificate() {
  previous_version="$(certificate_version)"
  while sleep "$reload_interval"; do
    current_version="$(certificate_version)"
    if [ "$current_version" != "$previous_version" ] && nginx -t; then
      nginx -s reload
      previous_version="$current_version"
    fi
  done
}

watch_certificate &
watcher_pid=$!
nginx -g 'daemon off;' &
nginx_pid=$!

stop() {
  kill -TERM "$nginx_pid" 2>/dev/null || true
  kill -TERM "$watcher_pid" 2>/dev/null || true
  wait "$nginx_pid" 2>/dev/null || true
}
trap stop INT TERM

set +e
wait "$nginx_pid"
status=$?
set -e
kill -TERM "$watcher_pid" 2>/dev/null || true
wait "$watcher_pid" 2>/dev/null || true
exit "$status"
