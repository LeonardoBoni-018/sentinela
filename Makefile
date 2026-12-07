.PHONY: install test lint fmt typecheck run check
install:   ; pip install -e ".[dev,api]"
test:      ; pytest
lint:      ; ruff check src tests
fmt:       ; ruff format src tests && ruff check --fix src tests
typecheck: ; mypy src
run:       ; python -m sentinela
check: lint typecheck test
