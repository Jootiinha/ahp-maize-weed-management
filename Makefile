.PHONY: install test lint validate analysis figures paper reproduce demo clean ui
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
demo:
	poetry run python scripts/create_demo.py
	poetry run python main.py --input data/processed/demo_reconstructed.xlsx --output outputs/demo --allow-reconstructed --latex paper/generated
clean:
	poetry run python scripts/clean.py

ui:
	poetry run streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true --browser.gatherUsageStats false
