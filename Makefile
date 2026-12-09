.PHONY: install run test lint format typecheck check docker-up docker-down

install:
	python -m pip install -e ".[dev]"

run:
	python run.py

test:
	python -m pytest

lint:
	ruff check app tests run.py gunicorn.conf.py scripts

format:
	ruff format app tests run.py gunicorn.conf.py scripts

typecheck:
	mypy

check: lint typecheck test

docker-up:
	docker compose up --build

docker-down:
	docker compose down
