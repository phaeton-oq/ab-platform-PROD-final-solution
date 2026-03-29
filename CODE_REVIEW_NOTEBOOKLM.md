# Code Review (NotebookLM)

Дата ревью: 8 марта 2026

## 1. Scope и методика
Проверены:
- код API/Service/Repository/Model слоёв в `src/app/*`;
- тесты в `tests/*`;
- конфиги и стартовые точки (`main.py`, scheduler, observability, db session).

Прогнаны проверки:
- `pytest -q` -> 28 passed;
- `ruff check src tests` -> OK;
- `ruff format --check src tests` -> OK;
- `pytest -q --cov=app --cov-report=term-missing` -> TOTAL 85% (3085 stmts, 451 missed).

## 2. Executive Summary
Проект в хорошем состоянии для демо/защиты: тесты зелёные, архитектура слоистая, контракты стабильны.

Критичных блокеров, ломающих основной сценарий, не найдено.

Найдены 2 высоких и 3 средних риска, которые важны для эксплуатации под реальной нагрузкой.

## 3. Findings (по приоритету)

### HIGH-1: Высокая кардинальность Prometheus метрик по `path`
- Где:
  - `src/app/main.py:88`
  - `src/app/main.py:91`
  - `src/app/main.py:92`
  - `src/app/main.py:94`
  - `src/app/observability/metrics.py:9`
  - `src/app/observability/metrics.py:14`
  - `src/app/observability/metrics.py:19`
- Что не так:
  - В лейблы метрик пишется сырой `request.url.path` (включая UUID/id в URL).
  - Это создаёт потенциально неограниченную кардинальность временных рядов.
- Риск:
  - рост памяти и деградация Prometheus/Grafana при реальном трафике.
- Рекомендация:
  - нормализовать путь до route-template (например `/api/v1/experiments/{experiment_id}`) либо ввести allowlist путей для метрик.

### HIGH-2: Гонка на dedup в ingest событий
- Где:
  - `src/app/services/event_ingest_service.py:31`
  - `src/app/services/event_ingest_service.py:85`
  - `src/app/repositories/events_repo.py:20`
  - `src/app/models/event.py:19`
- Что не так:
  - Используется check-then-insert (`exists_event_id` -> `create`) без атомарного upsert.
  - При конкурентных запросах оба потока могут пройти pre-check, один из insert упадёт на unique constraint.
- Риск:
  - 500/IntegrityError вместо корректного инкремента `duplicates`.
- Рекомендация:
  - обрабатывать `IntegrityError` как duplicate и/или использовать атомарную стратегию вставки (DB-specific upsert / insert ignore).

### MEDIUM-1: Интервалы scheduler фактически схлопываются к минимуму
- Где:
  - `src/app/workers/scheduler.py:31`
  - `src/app/workers/scheduler.py:37`
  - `src/app/workers/scheduler.py:41`
- Что не так:
  - Берётся `min(intervals)` и в каждом цикле выполняются все задачи.
  - Это игнорирует независимую частоту guardrails/pending/autopilot.
- Риск:
  - лишняя нагрузка, несоответствие ожиданиям конфигурации.
- Рекомендация:
  - перейти на per-job scheduling (отдельные next_run_at/таймеры) или отдельные worker loops.

### MEDIUM-2: Смешение стратегии миграций и auto-create schema
- Где:
  - `src/app/main.py:220`
  - `src/app/db/session.py:40`
- Что не так:
  - Одновременно есть Alembic миграции и `Base.metadata.create_all` на старте.
- Риск:
  - drift схемы и неоднозначное поведение между окружениями.
- Рекомендация:
  - для non-dev окружений отключать `auto_create_schema` и использовать только Alembic.

### LOW-1: Устаревший lifecycle API FastAPI
- Где:
  - `src/app/main.py:217`
  - `src/app/main.py:226`
- Что не так:
  - `@app.on_event("startup/shutdown")` помечен deprecated.
- Риск:
  - будущая несовместимость при обновлении FastAPI.
- Рекомендация:
  - перейти на lifespan handlers.

### LOW-2: Низкое покрытие критичных инфраструктурных модулей
- Где:
  - `src/app/utils/jsondsl.py` (14%)
  - `src/app/workers/scheduler.py` (41%)
  - `src/app/workers/guardrails_job.py` (40%)
  - `src/app/core/logging.py` (42%)
- Что не так:
  - покрытие ядра фоновых и DSL-механик ниже среднего.
- Риск:
  - сложнее ловить регрессии в edge-cases.
- Рекомендация:
  - добавить узкие unit-тесты на parser/evaluator DSL и scheduler loop поведение.

## 4. Что сделано хорошо
- Чёткое разделение слоёв: route -> service -> repository -> model.
- Хорошая тестовая база для B- и C-сценариев (интеграционные happy/negative path).
- Явные бизнес-инварианты в lifecycle и review-потоке.
- Наличие observability, runbook, traceability matrix, demo сценариев.
- C-фичи (notifications/learnings/autopilot) реализованы additive и не ломают B-flow.

## 5. Приоритетный план улучшений
1. Исправить метрики path-cardinality (HIGH-1).
2. Сделать ingest dedup атомарным/конкурентно-безопасным (HIGH-2).
3. Развести интервалы scheduler по задачам (MEDIUM-1).
4. Убрать `create_all` из non-dev профиля (MEDIUM-2).
5. Перевести lifecycle на lifespan (LOW-1).
6. Добрать точечные тесты на scheduler/jsondsl/logging (LOW-2).

## 6. Итоговая оценка
- Для защиты/демо: состояние сильное.
- Для production hardening: нужны доработки по конкурентности ingest и observability кардинальности.
- Текущее качество: хорошее, с понятным списком адресуемых техдолгов.
