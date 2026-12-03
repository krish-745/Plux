# Commands run inside the api container by default. For a local venv: make reset EXEC=
EXEC ?= docker compose exec api
PY ?= $(if $(EXEC),python,$(if $(wildcard .venv/bin/python),.venv/bin/python,python))

.PHONY: up down seed reset test lint eval tag

up:
	docker compose up -d --build

down:
	docker compose down

seed:
	$(EXEC) $(PY) -m app.cli seed

reset:
	$(EXEC) $(PY) -m app.cli reset

tag:
	$(EXEC) $(PY) -m app.cli tag

test:
	$(EXEC) $(PY) -m pytest -q

lint:
	$(EXEC) $(PY) -m ruff check app tests evals

eval:
	$(EXEC) $(PY) -m evals.run
