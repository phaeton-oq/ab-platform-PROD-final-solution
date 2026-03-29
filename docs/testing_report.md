# Отчет по тестированию

## Наборы тестов
- `tests/test_health.py`
- `tests/test_flags.py`
- `tests/test_experiments_lifecycle.py`
- `tests/test_decide_determinism.py`
- `tests/test_events_dedup_attribution.py`
- `tests/test_reports.py`
- `tests/test_guardrails.py`
- `tests/test_full_flow_smoke.py`
- `tests/test_criteria_closure.py`
- `tests/test_policy_and_hardening.py`

## Команды
```bash
pytest -q
```

Основной способ запуска coverage:
```bash
make cov
```

Эквивалентная raw команда:
```bash
pytest -q --cov=app --cov-report=term-missing
```

Последний зафиксированный результат покрытия:
- Command: `pytest -q --cov=app --cov-report=term-missing`
- Result: `TOTAL 3085 statements, 451 missed, 85% coverage`
- Numbers recorded at `2026-02-24`.

## Что покрывают тесты
- Включены негативные проверки для невалидных переходов статусов и некорректных событий.
- Включены интеграционные проверки критичного пути `decide -> event -> report/guardrail`.
- Включены проверки закрытия критериев: распределение весов, невалидные типы событий, корректная связь с decision, user protection и поведение dedup на крупном batch.
- Добавлены проверки hardening: policy-группы ревью, цикл `rejected -> reopen -> in_review`, limit/offset pagination и отказ на oversized batch.
