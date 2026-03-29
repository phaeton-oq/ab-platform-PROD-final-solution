# Сценарии демо (B1..B10 + optional C7/C9/C10)

## Сценарий 1: Happy-path decide -> events -> report
1. Создать флаг `button_color`.
2. Создать эксперимент с вариантами `A/B`, traffic 20.
3. Отправить на review и одобрить.
4. Запустить эксперимент.
5. Вызвать `POST /api/v1/decide` для субъекта.
6. Отправить события `exposure` и `conversion` с полученным `decision_id`.
7. Запросить `GET /api/v1/reports/experiments/{id}` с `from/to`.

Ожидается: непустые метрики по вариантам для выбранных метрик.

## Сценарий 2: Fallback на default
- Выполнить decide для флага без running-эксперимента.
- Ожидается: source=`default`.

## Сценарий 3: Fallback policy для review
- У владельца эксперимента нет approver group.
- Не-admin approver не может одобрить.
- Admin может одобрить с threshold=1.

## Сценарий 3b: Явная policy-группа для review
- Admin настраивает группу через `PUT /api/v1/approver-groups/{experimenter_id}`.
- Неназначенный approver получает `403` на `POST /api/v1/experiments/{id}/review`.
- Назначенный approver успешно делает approve.

## Сценарий 4: Dedup и атрибуция событий
- Отправить дубликат `event_id` в batch.
- Отправить conversion без exposure.
- Ожидается: дубликат учитывается в `duplicates`; conversion остается pending/rejected до появления exposure.

## Сценарий 5: Срабатывание guardrail
- Настроить guardrail на `error_rate` с низким threshold.
- Отправить error events, чтобы пересечь threshold.
- Основной путь: вызвать `POST /api/v1/admin/jobs/run`.
- Опционально: подождать цикл scheduler.
- Ожидается: эксперимент ставится на паузу или auto-rollback + появляется trigger в audit endpoint.

## C Feature Scenario: C7 Notifications
1. Create notification rule for `experiment_started`.
2. Start experiment and verify new record in `GET /api/v1/notifications/deliveries`.
3. Call `POST /api/v1/notifications/test` twice with same `dedup_key` and verify `skipped_dedup` on second call.
4. Create rule with `rate_limit_count=1` and verify second test call returns `skipped_rate_limit`.

## C Feature Scenario: C9 Learnings Library
1. Complete experiment via `POST /api/v1/experiments/{id}/complete`.
2. Create learning via `POST /api/v1/learnings`.
3. Update via `PATCH /api/v1/learnings/{id}` and verify revision history via `GET /api/v1/learnings/{id}/revisions`.
4. Run `GET /api/v1/learnings/similar/{experiment_id}` and show deterministic score ordering.

## C Feature Scenario: C10 Autopilot Ramp-up
1. Create plan via `POST /api/v1/experiments/{id}/autopilot/plan`.
2. Start autopilot via `POST /api/v1/experiments/{id}/autopilot/start`.
3. Generate exposures/events and run `POST /api/v1/admin/jobs/run` to produce `step_up` / safety decision.
4. Show audit log via `GET /api/v1/experiments/{id}/autopilot/history`.

## Demo shortcut: run jobs manually
- For demo you can call `POST /api/v1/admin/jobs/run` instead of waiting for scheduler ticks.
- This endpoint runs pending attribution reconciliation, guardrails evaluation and autopilot evaluation in sequence.
