# On Windows without make, use: powershell -File scripts/tasks.ps1 <dev|seed|test|demo|lint>
PY ?= api/.venv/bin/python
ifeq ($(OS),Windows_NT)
PY = api/.venv/Scripts/python
endif

.PHONY: dev api web seed test demo lint hospitals

dev:            ## web + api, simulated channel (SQLite by default; `docker compose up -d db` for Postgres)
	$(MAKE) -j2 api web

api:
	cd api && ../$(PY) -m uvicorn app.main:app --reload --port 8000

web:
	cd web && npm run dev

seed:           ## synthetic donors, hospitals, sample past requests
	cd api && ../$(PY) -m app.seed

test:           ## api unit tests
	cd api && ../$(PY) -m pytest -q

demo:           ## full happy path in the terminal
	cd api && ../$(PY) ../scripts/demo_flow.py

lint:
	cd api && ../$(PY) -m ruff check . && cd ../web && npm run lint && npx tsc --noEmit

hospitals:      ## rebuild data/hospitals.json from cached raw geodata
	$(PY) scripts/build_hospitals.py
