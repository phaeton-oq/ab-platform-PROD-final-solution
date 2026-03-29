.PHONY: install dev up down logs test cov lint format migrate clean

install:
	python -m pip install --upgrade pip
	python -m pip install -e .[dev]

dev:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --app-dir src

up:
	docker compose up --build -d

down:
	docker compose down -v

logs:
	docker compose logs -f api

test:
	pytest -q

cov:
	pytest -q --cov=app --cov-report=term-missing

lint:
	ruff check src tests

format:
	ruff format src tests

migrate:
	alembic upgrade head

clean:
	python -c "from pathlib import Path; import shutil; [shutil.rmtree(p, ignore_errors=True) for p in Path('.').rglob('__pycache__') if p.is_dir()]; [p.unlink() for p in Path('.').rglob('*.pyc') if p.is_file()]; [shutil.rmtree(Path(d), ignore_errors=True) for d in ('.pytest_cache', '.ruff_cache', 'build', 'dist')]; Path('.coverage').unlink(missing_ok=True); [shutil.rmtree(p, ignore_errors=True) for p in Path('.').rglob('*.egg-info') if p.is_dir()]"
