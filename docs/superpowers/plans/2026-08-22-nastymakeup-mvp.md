# Nasty Makeup MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Завершить MVP с тонким Vue-клиентом, FastAPI backend в слоях views/usecases/services/infrastructure, PostgreSQL и серверным Docker Compose deploy.

**Architecture:** Vue отвечает только за отображение, ввод, API-вызовы, UI-состояние сессии и навигацию. Backend направляет зависимости как `views -> usecases -> services -> infrastructure`: FastAPI views преобразуют HTTP, use cases оркестрируют сценарии, services реализуют операции пользователей/паролей/JWT, infrastructure содержит SQLAlchemy и Alembic.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2 async, Alembic, PostgreSQL, pwdlib Argon2, PyJWT, Pytest, Vue 3, TypeScript, Vite, Vue Router, vue-i18n, Docker Compose, Nginx, Certbot.

**Spec:** `docs/superpowers/specs/2026-08-22-nastymakeup-mvp-design.md`

## Global Constraints

- Не выполнять Git commit, staging, branch, push или PR operations.
- Автоматические тесты создаются только в `backend/tests` и запускаются Pytest.
- Не добавлять Vitest, Vue Test Utils, Playwright или frontend/E2E test files.
- Frontend проверяется только TypeScript production build, ESLint и ручным браузерным просмотром.
- Frontend не содержит бизнес-валидации, работы с JWT или решений об активности пользователя.
- Видимый текст хранится только в `frontend/src/locales/ru.json`.
- Backend endpoint views не импортируют repository/infrastructure напрямую и не проверяют пароль/JWT самостоятельно; `views/dependencies.py` является явным composition root и собирает зависимости слоёв.
- Backend use case не импортирует FastAPI/Starlette и не работает с cookies/HTTP responses.
- Services не зависят от FastAPI; SQLAlchemy details изолированы в infrastructure.
- Production cookie: `nasty_session`, HttpOnly, Secure, SameSite=Lax, Path=/.
- Production публикует только host ports 80/443; backend и PostgreSQL остаются во внутренней Docker network.
- Утверждённый фон использует `blur(7.5px)`.

## Target File Map

```text
backend/app/main.py
backend/app/config.py
backend/app/views/auth.py
backend/app/views/health.py
backend/app/views/dependencies.py
backend/app/views/errors.py
backend/app/views/schemas.py
backend/app/usecases/auth.py
backend/app/usecases/seed_user.py
backend/app/services/passwords.py
backend/app/services/tokens.py
backend/app/services/users.py
backend/app/infrastructure/db.py
backend/app/infrastructure/models.py
backend/app/infrastructure/user_repository.py
backend/app/commands/seed_user.py
backend/alembic/
backend/tests/test_architecture.py
backend/tests/test_services_*.py
backend/tests/test_usecases_*.py
backend/tests/test_views_*.py

frontend/src/api/auth.ts
frontend/src/composables/useSession.ts
frontend/src/router.ts
frontend/src/i18n.ts
frontend/src/locales/ru.json
frontend/src/components/SceneBackground.vue
frontend/src/views/LoginView.vue
frontend/src/views/AppView.vue
frontend/src/assets/auth.css
frontend/nginx/nginx.conf.template
frontend/nginx/entrypoint.sh

docker-compose.yml
docker-compose.dev.yml
.env.example
deploy/check-env.sh
deploy/deploy.sh
deploy/renew-certificates.sh
README.md
Makefile
```

---

### Task 1: Enforce backend layer boundaries

**Files:**
- Create: `backend/tests/test_architecture.py`
- Create: `backend/app/views/__init__.py`
- Create: `backend/app/usecases/__init__.py`
- Create: `backend/app/infrastructure/__init__.py`
- Move: current `api/*` to `views/*`
- Move: current `db.py`, `models/*`, `repositories/*` to `infrastructure/*`
- Modify: `backend/app/main.py`
- Modify: `backend/alembic/env.py`
- Modify: `backend/tests/conftest.py`

**Interfaces:**
- Produces: importable packages `app.views`, `app.usecases`, `app.services`, `app.infrastructure`.
- Produces invariant: views import usecases/services only; usecases do not import FastAPI; services do not import FastAPI.

- [ ] **Step 1: Write failing architecture tests**

Use Python `ast` to inspect imports rather than introducing another dependency:

```python
def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module is not None
    }


def test_views_do_not_import_infrastructure() -> None:
    forbidden = ("app.infrastructure", "app.repositories", "app.models", "app.db")
    for path in (APP_ROOT / "views").glob("*.py"):
        if path.name == "dependencies.py":
            continue
        assert not any(
            module.startswith(forbidden)
            for module in imported_modules(path)
        ), path


def test_usecases_do_not_import_web_framework() -> None:
    for path in (APP_ROOT / "usecases").glob("*.py"):
        modules = imported_modules(path)
        assert not any(module.startswith(("fastapi", "starlette")) for module in modules), path
```

Also assert that legacy packages `app.api`, `app.repositories`, `app.models` contain no Python source modules and that module `app.db` no longer exists. Generated bytecode caches may remain if the execution harness refuses their deletion.

- [ ] **Step 2: Run test and verify RED**

Run: `cd backend && uv run pytest tests/test_architecture.py -v`

Expected: FAIL because current code still uses legacy API/repository/model paths.

- [ ] **Step 3: Move infrastructure without changing behavior**

Create focused modules:

- `infrastructure/models.py`: `Base` and `User` only;
- `infrastructure/db.py`: `get_engine()` and `get_session()`;
- `infrastructure/user_repository.py`: normalized lookup/create operations.

Update Alembic and test imports. Delete legacy Python modules only after all references have moved.

- [ ] **Step 4: Move HTTP adapters into views**

Move schemas, error handler, dependencies, auth router and health router under `app.views`. Keep endpoint paths and JSON contracts unchanged. Update `main.py` to include only view routers and error handler.

- [ ] **Step 5: Verify layer structure**

Run:

```bash
cd backend
uv run pytest tests/test_architecture.py -v
uv run pytest -v
uv run ruff check app tests alembic
uv run mypy app
```

Expected: architecture and all existing behavior tests pass.

---

### Task 2: Put authentication orchestration into use cases

**Files:**
- Create: `backend/app/services/users.py`
- Modify: `backend/app/services/passwords.py`
- Modify: `backend/app/services/tokens.py`
- Create: `backend/app/usecases/auth.py`
- Create: `backend/tests/test_usecases_auth.py`
- Modify: `backend/app/views/dependencies.py`
- Modify: `backend/app/views/auth.py`
- Modify: `backend/tests/test_views_auth.py`

**Interfaces:**
- `UserService(session).get_by_email(email)`, `get_by_id(user_id)`, `create(email, password_hash)`.
- `PasswordService.hash`, `verify`, `verify_dummy`.
- `TokenService(settings).create(user_id)`, `decode(token)`.
- `LoginUseCase.execute(email, password) -> LoginResult(user, token, max_age)`.
- `GetCurrentUserUseCase.execute(token) -> User`.
- Domain errors: `InvalidCredentials`, `Unauthorized`.

- [ ] **Step 1: Write failing use-case tests**

Use AsyncMock service interfaces; these are backend tests of orchestration:

```python
async def test_login_usecase_returns_user_and_session_token() -> None:
    users = create_user_service_mock(active=True)
    passwords = create_password_service_mock(valid=True)
    tokens = create_token_service_mock(token="session-token")
    usecase = LoginUseCase(users, passwords, tokens, ttl_seconds=1800)

    result = await usecase.execute("test@example.com", "local-test-password")

    assert result.user.email == "test@example.com"
    assert result.token == "session-token"
    assert result.max_age == 1800


async def test_unknown_user_runs_dummy_verify_and_raises() -> None:
    users = create_user_service_mock(user=None)
    passwords = create_password_service_mock(valid=False)
    usecase = LoginUseCase(users, passwords, create_token_service_mock(), 1800)

    with pytest.raises(InvalidCredentials):
        await usecase.execute("missing@example.com", "wrong-password")

    passwords.verify_dummy.assert_called_once_with("wrong-password")
```

Add inactive user, wrong password, valid current-user token, malformed token and missing/inactive current user cases.

- [ ] **Step 2: Run use-case tests and verify RED**

Run: `cd backend && uv run pytest tests/test_usecases_auth.py -v`

Expected: FAIL because use-case classes and service classes do not exist.

- [ ] **Step 3: Implement service classes**

Wrap existing password/JWT functions in stateless classes. `UserService` alone knows the infrastructure repository. Services expose domain operations and no FastAPI objects.

- [ ] **Step 4: Implement framework-free use cases**

`LoginUseCase` selects invalid-credential behavior, calls dummy verification for unknown users, rejects inactive users, and creates the session token. `GetCurrentUserUseCase` decodes the token, loads the user and rejects missing/inactive users. Neither module imports FastAPI, Cookie, Response or HTTP status constants.

- [ ] **Step 5: Make views thin adapters**

FastAPI dependencies construct services/usecases. Auth views only:

- parse `LoginRequest`;
- call `usecase.execute`;
- map domain errors to stable API errors;
- set/delete cookie;
- serialize `UserResponse`.

No view may import repository, password service function or token implementation.

- [ ] **Step 6: Verify use cases and views**

Run:

```bash
cd backend
uv run pytest tests/test_usecases_auth.py tests/test_views_auth.py tests/test_architecture.py -v
uv run pytest -v
uv run ruff check app tests alembic
uv run mypy app
```

Expected: full backend suite passes and boundaries remain enforced.

---

### Task 3: Refactor seed/readiness and finish backend verification

**Files:**
- Create: `backend/app/usecases/seed_user.py`
- Modify: `backend/app/commands/seed_user.py`
- Modify: `backend/app/views/health.py`
- Create: `backend/tests/test_usecases_seed_user.py`
- Rename: backend API tests to `test_views_auth.py` and `test_views_health.py`
- Modify: `backend/Dockerfile`

**Interfaces:**
- `SeedUserUseCase.execute(email, password) -> SeedResult(user, created)`.
- `GET /api/health` and `GET /api/health/ready` preserve existing contracts.

- [ ] **Step 1: Write failing seed use-case tests**

```python
async def test_seed_creates_missing_user_with_hash() -> None:
    users = create_user_service_mock(user=None)
    passwords = create_password_service_mock(hash_value="encoded-password")
    result = await SeedUserUseCase(users, passwords).execute(
        "test@example.com", "local-test-password"
    )

    assert result.created is True
    users.create.assert_awaited_once_with("test@example.com", "encoded-password")


async def test_seed_returns_existing_user_without_update() -> None:
    users = create_user_service_mock(user=existing_user)
    result = await SeedUserUseCase(users, create_password_service_mock()).execute(
        "TEST@example.com", "local-test-password"
    )

    assert result == SeedResult(user=existing_user, created=False)
    users.create.assert_not_awaited()
```

- [ ] **Step 2: Run and verify RED**

Run: `cd backend && uv run pytest tests/test_usecases_seed_user.py -v`

Expected: FAIL because `SeedUserUseCase` is missing.

- [ ] **Step 3: Implement seed use case and command adapter**

Command creates `UserService` and `PasswordService`, calls use case, and prints only `created` or `already_exists`. It never prints environment values.

- [ ] **Step 4: Keep readiness as an infrastructure adapter**

Health view may consume `SessionDependency` for the technical readiness probe because it is not a business use case. Только `views/dependencies.py` импортирует infrastructure session provider; `views/health.py` не импортирует repository или infrastructure напрямую.

- [ ] **Step 5: Verify complete backend**

Run:

```bash
cd backend
uv run pytest -v
uv run ruff check app tests alembic
uv run mypy app
uv build
```

Expected: zero failures, lint/type checks clean, package builds.

---

### Task 4: Reduce frontend to a thin, test-free Vue client

**Files:**
- Modify: `frontend/package.json`
- Modify: `frontend/tsconfig.app.json`
- Modify: `frontend/tsconfig.node.json`
- Delete: `frontend/vitest.config.ts`
- Delete: `frontend/src/**/*.spec.ts`
- Delete: generated adjacent `.js`, `.d.ts`, and `.tsbuildinfo` outputs, preserving source `env.d.ts`
- Modify: `frontend/src/api/auth.ts`
- Modify: `frontend/src/composables/useSession.ts`
- Modify: `frontend/src/router.ts`
- Modify: `frontend/src/i18n.ts`

**Interfaces:**
- `authApi`: typed HTTP calls only.
- `useSession`: current user/status and API orchestration only.
- Router guard: restore session through `/api/auth/me`, then redirect based only on backend result.

- [ ] **Step 1: Remove frontend test toolchain**

Remove Vitest, Vue Test Utils, jsdom and Playwright dependencies/scripts. Keep only `dev`, `build`, `preview`, `lint`, `format`, and `format:check`. Run `npm install` to refresh lockfile.

- [ ] **Step 2: Stop TypeScript from emitting beside source**

Set `noEmit: true` in both TypeScript project configs. Remove generated outputs from the earlier composite build. ESLint must ignore `dist` and must never scan generated artifacts.

- [ ] **Step 3: Keep API/session logic presentation-only**

`authApi` sends/receives typed JSON and maps transport error codes. `useSession` stores `unknown/authenticated/guest`, calls API and clears local UI state. It does not parse JWT, validate password rules, inspect user activity or derive permissions.

- [ ] **Step 4: Verify thin client statically**

Run:

```bash
cd frontend
npm run lint
npm run format:check
npm run build
```

Expected: zero tests are discovered because no frontend test command/files exist; lint and production build pass.

---

### Task 5: Implement approved login and protected views

**Files:**
- Create: `frontend/src/assets/background.jpg`
- Create: `frontend/src/components/SceneBackground.vue`
- Modify: `frontend/src/views/LoginView.vue`
- Modify: `frontend/src/views/AppView.vue`
- Create: `frontend/src/assets/auth.css`
- Modify: `frontend/src/main.ts`
- Modify: `frontend/src/locales/ru.json`

**Interfaces:**
- Login view calls only `session.login(email, password)` and routes to `/app`.
- App view calls only `session.logout()` and routes to `/login`.
- All copy resolves through vue-i18n.

- [ ] **Step 1: Port shared background**

Copy the approved source image and implement scene/veil/glow/parallax with reduced-motion support. Required CSS:

```css
.scene-background__image {
  position: absolute;
  inset: -10%;
  background: linear-gradient(105deg, rgb(67 41 48 / 38%), rgb(38 67 67 / 12%)),
    url('./background.jpg') center / cover;
  filter: blur(7.5px) saturate(.94);
  transform: translate3d(var(--bg-x), var(--bg-y), 0) scale(1.09);
}
```

- [ ] **Step 2: Implement semantic login form**

Use real labels/inputs/button, autocomplete, Enter submit, disabled loading state and `role="alert"`. Map backend codes to locale keys. Do not add client password/email business validation beyond native input semantics.

- [ ] **Step 3: Implement protected blank view**

Render only shared background and top-right localized logout button. Logout clears UI state in `finally` and uses `router.replace('/login')`.

- [ ] **Step 4: Verify build and copy boundary**

Run:

```bash
cd frontend
npm run lint
npm run format:check
npm run build
rg -n '[А-Яа-яЁё]' src --glob '!locales/ru.json'
```

Expected: build/lint/format pass; Russian search returns only non-visible developer text if any, otherwise empty.

- [ ] **Step 5: Manually inspect in browser**

Open 1440x900 and mobile viewports. Confirm variant 3, `7.5px` blur, loading/error states, protected blank page and logout redirect.

---

### Task 6: Build separate production containers and Nginx routing

**Files:**
- Create: `.dockerignore`
- Create: `.env.example`
- Create: `docker-compose.yml`
- Create: `docker-compose.dev.yml`
- Modify: `backend/Dockerfile`
- Create: `frontend/Dockerfile`
- Create: `frontend/nginx/nginx.conf.template`
- Create: `frontend/nginx/entrypoint.sh`
- Create: `deploy/check-env.sh`

**Interfaces:**
- Services: `frontend`, `backend`, `db`, `migrate`, `seed`, `certbot`.
- Host 80 -> frontend 8080; host 443 -> frontend 8443.
- `/api` -> `backend:8000`; SPA fallback -> `/index.html`.

- [ ] **Step 1: Create safe environment template and validator**

Template documents domain, ACME email, DB, JWT, cookie, seed user and image mode with visibly non-production examples. Validator prints missing variable names only.

- [ ] **Step 2: Implement images and Compose health ordering**

Use non-root backend/frontend runtime users. PostgreSQL has `pg_isready`; migration and seed are one-shot services; backend waits for healthy DB; frontend waits for healthy backend. Do not publish 8000 or 5432.

- [ ] **Step 3: Implement Nginx HTTP/TLS selection**

Entrypoint uses HTTP-only bootstrap until real certificate files exist, then renders HTTPS config. Nginx serves ACME webroot, SPA and `/api` reverse proxy.

- [ ] **Step 4: Validate infrastructure configuration**

Run:

```bash
bash -n deploy/check-env.sh frontend/nginx/entrypoint.sh
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example build backend frontend
```

Expected: syntax/config valid and both images build.

---

### Task 7: Implement idempotent server deployment

**Files:**
- Create: `deploy/deploy.sh`
- Create: `deploy/renew-certificates.sh`
- Modify: `docker-compose.yml`
- Create: `README.md`
- Create: `Makefile`

**Interfaces:**
- Server entrypoint: `./deploy/deploy.sh`.
- Modes: `DEPLOY_MODE=build` or `DEPLOY_MODE=pull`.

- [ ] **Step 1: Implement strict preflight**

Use `set -Eeuo pipefail`; validate `.env`, Docker/Compose, domain prerequisites and port listeners. Warn about firewall/security group without changing UFW or SSH.

- [ ] **Step 2: Implement ordered deployment**

Execute build/pull, start DB, migrate, seed, start backend/frontend, bootstrap certificate if absent, restart frontend into TLS mode, start Certbot renewal and check HTTPS health with bounded retries.

- [ ] **Step 3: Implement renewal**

Certbot service owns the periodic schedule. Renewal script reloads frontend Nginx after a successful attempt; no duplicate host cron is created.

- [ ] **Step 4: Document operation and rollback**

README covers clone, `.env`, deploy, DNS, 80/443, build/pull, health endpoints, persistent volumes and rollback by checking out a chosen revision and redeploying.

- [ ] **Step 5: Validate scripts without remote mutation**

Run:

```bash
bash -n deploy/*.sh frontend/nginx/entrypoint.sh
docker compose --env-file .env.example config --quiet
```

If ShellCheck exists, additionally run `shellcheck deploy/*.sh frontend/nginx/entrypoint.sh`; absence of ShellCheck is reported as an external tooling prerequisite, not replaced by frontend tests.

---

### Task 8: Final backend-only automated verification and manual browser acceptance

**Files:**
- Modify: `README.md`
- Modify: `Makefile`

- [ ] **Step 1: Run every backend automated test and quality check fresh**

```bash
cd backend
uv run pytest -v
uv run ruff check app tests alembic
uv run mypy app
uv build
```

- [ ] **Step 2: Run frontend static checks only**

```bash
cd frontend
npm run lint
npm run format:check
npm run build
```

- [ ] **Step 3: Validate and start the local stack**

```bash
docker compose --env-file .env.example config --quiet
docker compose --env-file .env.example build backend frontend
docker compose -f docker-compose.yml -f docker-compose.dev.yml --env-file .env.example up -d
docker compose ps
```

- [ ] **Step 4: Verify backend endpoints through the local Nginx entrypoint**

Check liveness/readiness, login, me and logout using the synthetic local test account from `.env.example`. Do not add a browser test harness.

- [ ] **Step 5: Complete manual browser review**

Open `/login`, verify desktop/mobile layout, sign in, reload `/app`, sign out and confirm redirect. Inspect that the background remains `7.5px` blur and `/app` contains only logout.

- [ ] **Step 6: Review complete working tree without Git mutation**

Compare code to all updated spec criteria. Report backend test count, frontend build result, container status and remaining external DNS/server prerequisites. Do not stage or commit.
