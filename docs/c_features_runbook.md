# Runbook по C-фичам (C7 + C9 + C10)

Этот runbook покрывает только дополнительные фичи части C.

## 1. Предусловия

1. Сервис запущен (`docker compose up --build -d` или локально через `uvicorn`).
2. API доступен по адресу `http://localhost:8000`.
3. Используй заголовки:
   - `X-User-Id: admin`
   - `X-Role: admin`

## 2. Демо C7 Notifications

1. Создай правило:
   - `POST /api/v1/notifications/rules`
   - пример: `event_type=experiment_started`, `channel_type=webhook`, `channel_target=mock://alerts`
2. Запусти эксперимент и проверь доставку:
   - `GET /api/v1/notifications/deliveries?event_type=experiment_started`
3. Сценарий dedup:
   - вызови `POST /api/v1/notifications/test` дважды с одинаковым `metadata.dedup_key`
   - у второго результата ожидается `status=skipped_dedup`
4. Сценарий rate limit:
   - создай правило с `rate_limit_count=1`, `dedup_window_seconds=0`
   - у второго тестового вызова ожидается `status=skipped_rate_limit`

## 3. Демо C9 Learnings

1. Заверши эксперимент:
   - `POST /api/v1/experiments/{id}/complete`
2. Создай learning:
   - `POST /api/v1/learnings`
3. Обнови learning:
   - `PATCH /api/v1/learnings/{learning_id}`
4. Покажи ревизии:
   - `GET /api/v1/learnings/{learning_id}/revisions`
5. Покажи похожие:
   - `GET /api/v1/learnings/similar/{experiment_id}?limit=10`

Ожидание: детерминированная сортировка по score.

## 4. Демо C10 Autopilot

1. Создай план:
   - `POST /api/v1/experiments/{id}/autopilot/plan`
2. Запусти autopilot:
   - `POST /api/v1/experiments/{id}/autopilot/start`
3. Сгенерируй события (`exposure`, `error`, опционально `latency`).
4. Основной путь проверки: вручную вызови `POST /api/v1/admin/jobs/run`, чтобы сразу выполнить оценку без ожидания scheduler.
5. Посмотри историю:
   - `GET /api/v1/experiments/{id}/autopilot/history`
6. Ручные действия:
   - `POST /api/v1/experiments/{id}/autopilot/override-step`
   - `POST /api/v1/experiments/{id}/autopilot/stop`

Ожидаемые решения: `step_up`, `hold`, `pause`, `step_back`, `manual_override`.

Примечание по стабильному демо:
1. В C10 есть гейт `min_step_minutes`.
2. Для демонстрации лучше ставить `min_step_minutes=1`.
3. Сделай остальные шаги примерно за 1 минуту, затем вызови `POST /api/v1/admin/jobs/run` и проверь, что появились решения в истории.

## 5. Примечания для воспроизводимости у жюри

1. Уведомления по умолчанию работают в dry-run (`NOTIFICATIONS_DRY_RUN=true`).
2. Для базового демо не нужны внешние токены чатов.
3. Все ветки решений проверяются через API (`deliveries`, `revisions`, `autopilot/history`).
