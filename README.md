# Nasty Makeup MVP

Готовый минимальный сайт с авторизацией: Vue-клиент, FastAPI, PostgreSQL и Nginx. После входа открывается защищённая пустая страница с фоном и кнопкой выхода. Весь видимый текст клиента находится в одном файле [`frontend/src/locales/ru.json`](frontend/src/locales/ru.json).

## Архитектура

- `frontend` — максимально тонкий Vue-клиент: отображает состояние, вызывает относительные `/api/*` и не содержит бизнес-логики.
- `backend` — FastAPI в направлении `views → usecases → services → infrastructure`.
- `db` — PostgreSQL без опубликованного наружу порта в production Compose.
- Nginx встроен в отдельный frontend-образ: root master читает TLS-ключ, worker-процессы работают от непривилегированного пользователя, SPA и `/api` доступны только через него.
- Для `POST /api/auth/login` включено ограничение частоты запросов.
- Тесты есть только у backend.

## Локальная разработка

Требуются Docker с Compose plugin, либо локально Python 3.12 + `uv` и Node.js 24 + npm.

```bash
cp .env.example .env
# Для локального запуска замените шаблонные значения в .env.
docker compose -f docker-compose.dev.yml up --build
```

Клиент будет доступен на `http://localhost:5173`, API — на `http://localhost:8000`. Dev Compose сам применяет миграцию и создаёт тестового пользователя из `.env`.

Проверки проекта:

```bash
make check
```

## Развёртывание на сервере

Перед запуском:

1. Используйте Ubuntu Server и направьте A/AAAA-запись домена на сервер.
2. Откройте входящие TCP-порты 80 и 443 во внешнем firewall/security group.
3. Установите Git, Docker Engine, Docker Compose plugin и `curl`.

Последовательность после подключения по SSH:

```bash
git clone <адрес-вашего-репозитория> nastymakeup
cd nastymakeup
cp .env.example .env
nano .env
./deploy/deploy.sh
```

В `EXPECTED_SERVER_IPS` перечислите через запятую все публичные IPv4/IPv6 сервера, на которые должен указывать домен. Скрипт проверит `.env`, Ubuntu, точное соответствие DNS, занятость портов и активные правила UFW, соберёт или скачает образы, поднимет БД, применит миграции, идемпотентно создаст тестового пользователя, запустит backend/frontend, получит или обновит сертификат и проверит сайт через Nginx. Правила внешнего cloud firewall/security group скрипт проверить не может — порты 80/443 нужно открыть до запуска.

### Режимы образов

- `DEPLOY_MODE=build` — backend и frontend собираются из клонированного репозитория на сервере.
- `DEPLOY_MODE=pull` — используются `BACKEND_IMAGE` и `FRONTEND_IMAGE` из registry; значения не должны оканчиваться на `:local`.

По умолчанию выпускается production-сертификат. Для отдельной репетиции можно временно установить `LETSENCRYPT_STAGING=true`, но staging-сертификат затем потребуется удалить вручную перед production-выпуском. Удаление сертификата — административная операция и намеренно не выполняется скриптом автоматически.

Продление сертификатов выполняет постоянно работающий `certbot-renew` каждые 12 часов. Frontend следит за изменением сертификата и безопасно перечитывает его после `nginx -t`. Для внепланового ручного запуска:

```bash
./deploy/renew-certificates.sh
```

Certbot обновит сертификат только при необходимости, затем Nginx перечитает его без остановки контейнера. TLS-режим выбирается автоматически по наличию сертификата, поэтому обычный последующий `docker compose up -d` не отключит HTTPS.

## Health endpoints

- `GET /api/health` — liveness backend.
- `GET /api/health/ready` — readiness backend и PostgreSQL.
- `GET /nginx-health` — liveness frontend/Nginx.

## Rollback

Для режима `pull` верните в `.env` предыдущие теги `BACKEND_IMAGE` и `FRONTEND_IMAGE`, затем снова запустите `./deploy/deploy.sh`. Для режима `build` переключите репозиторий на предыдущий подтверждённый commit и запустите тот же скрипт. Alembic-миграции в MVP только добавляют таблицу и совместимы назад; автоматический downgrade намеренно не выполняется. Перед будущими разрушающими миграциями нужно отдельно сохранить дамп PostgreSQL volume.

## Основные команды

```bash
docker compose ps
docker compose logs -f --tail=200
docker compose down
```

Данные PostgreSQL и сертификаты хранятся в именованных Docker volumes и не удаляются командой `docker compose down`.
