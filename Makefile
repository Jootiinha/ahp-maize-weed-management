.PHONY: install test lint validate analysis figures paper reproduce clean ui
install:
	poetry install
lint:
	poetry run ruff check src tests scripts main.py app.py
test:
	poetry run pytest -q
validate:
	poetry check --lock
analysis:
	poetry run python main.py --latex paper/generated
figures: analysis
paper:
	poetry run python scripts/build_paper.py
reproduce: validate lint test analysis paper
clean:
	poetry run python scripts/clean.py

ui:
	poetry run python app.py
