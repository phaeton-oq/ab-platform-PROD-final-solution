# AB Platform (LOTTY) — реализация критериев B1..B10 и optional C7/C9/C10

## 1. Что это

Это backend-платформа для A/B-экспериментов:
- хранение feature flags;
- создание и жизненный цикл экспериментов;
- выдача вариантов через `POST /api/v1/decide`;
- прием событий через `POST /api/v1/events/batch`;
- отчеты, guardrails и аудит;
- наблюдаемость (`/health`, `/ready`, `/metrics`).

## 2. Предварительные требования

- Python 3.11+
- Docker Desktop (для запуска через Compose)
- Git (для работы с репозиторием)

## 3. Подготовка окружения

Создай `.env` из шаблона:

```bash
cp .env.example .env
```

В PowerShell:

```powershell
Copy-Item .env.example .env
```

Подробный пошаговый runbook: `docs/runbook.md`.

## 4. Запуск в Docker

```bash
docker compose up --build -d
```

API будет доступен на `http://localhost:8000`.

Остановить:

```bash
docker compose down
```

Логи:

```bash
docker compose logs -f api
docker compose logs -f db
```

## 5. Локальный запуск (без Docker)

```bash
python -m pip install -e .[dev]
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --app-dir src
```

Для браузера открывай `http://localhost:8000/docs` (не `0.0.0.0`).

## 6. Базовые проверки

- `GET /health` -> liveness
- `GET /ready` -> readiness (доступность БД)
- `GET /metrics` -> метрики Prometheus
- Swagger UI -> `http://localhost:8000/docs`

## 7. Быстрый демо-сценарий

1. Создать флаг.
2. Создать эксперимент.
3. Отправить на ревью, одобрить, запустить.
4. Вызвать `POST /api/v1/decide`.
5. Отправить `POST /api/v1/events/batch` (`exposure` + `conversion`).
6. Получить отчет `GET /api/v1/reports/experiments/{id}`.

Готовые JSON-шаблоны: `DEMO_SWAGGER_PAYLOADS_RU.txt`.

Подробные сценарии: `docs/demo_scenarios.md`.

## 8. Ручной запуск фоновых задач для демо

Чтобы не ждать тик scheduler, можно вызвать:

```bash
curl -X POST http://localhost:8000/api/v1/admin/jobs/run \
  -H "X-User-Id: admin" \
  -H "X-Role: admin"
```

## 9. Команды качества

```bash
make test
make lint
make format
make cov
```

Эквивалентно:

```bash
pytest -q
ruff check src tests
ruff format --check src tests
pytest -q --cov=app --cov-report=term-missing
```

## 10. Важные дополнения API (hardening)

- Политики аппруверов: `GET/PUT /api/v1/approver-groups/{experimenter_id}` (только `admin`).
- Повторный цикл после reject: `POST /api/v1/experiments/{id}/reopen`.
- Пагинация: `limit/offset` для `/api/v1/flags`, `/api/v1/users`, `/api/v1/experiments`.
- Лимит batch-событий: `EVENTS_BATCH_MAX_SIZE` (при превышении возвращается `422`).
- В Swagger заголовки `X-User-Id` и `X-Role` можно задать через кнопку `Authorize`.

## 11. Документация проекта

- `docs/runbook.md` — запуск и эксплуатационные проверки.
- `docs/testing_report.md` — тесты и покрытие.
- `docs/observability.md` — метрики и логи.
- `docs/traceability_matrix.md` — матрица соответствия критериям.
- `docs/architecture/c4_context.md` — C4 L1.
- `docs/architecture/c4_container.md` — C4 L2.
- `docs/architecture/c4_component.md` — C4 L3.
- `docs/repository_map.md` — карта репозитория.
- `docs/adr.md` — архитектурные решения.
- `docs/limitations.md` — ограничения MVP.

## 12. Дополнительные фичи части C

В репозитории реализованы дополнительные фичи:

1. `C7` — платформа уведомлений.
2. `C9` — библиотека learnings.
3. `C10` — autopilot ramp-up.

Новые группы API:
- `/api/v1/notifications/*`
- `/api/v1/learnings/*`
- `/api/v1/experiments/{id}/autopilot/*`

Пошаговый сценарий по C-фичам: `docs/c_features_runbook.md`.

## 13. Примечания

- Текущая версия закрывает обязательные критерии B1..B10 и включает дополнительные фичи C7/C9/C10.
- Модель авторизации — header-based RBAC для воспроизводимого демо.
- `.dockerignore` облегчает контекст сборки Docker (исключены кэши/venv/логи).
- Для написания миграций(alembic) был использован codex 5.3

## 14. В догоночку сказать

- Скорее всего я сюда залезу ещё раз, буду как то менять, хз. Но если
это случится, то создам под это новую репу, в текущей коммитов кроме возможной подправки ридмика не будет. А за обновлениями милости прошу в мой тгк https://t.me/cmd_phaeton_oq

![rukiaaaaaaaaaaa](https://github.com/user-attachments/assets/4ece28a4-53dd-482d-a6b5-93bd3588ce67)


