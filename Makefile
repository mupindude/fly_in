.PHONY: install run debug clean lint lint-strict test

MAP ?= maps/easy/01_linear_path.txt

MYPY_FLAGS = --warn-return-any \
			--warn-unused-ignores \
			--ignore-missing-imports \
			--disallow-untyped-defs \
			--check-untyped-defs

install:
	uv sync

run:
	uv run python -m src $(MAP)

debug:
	uv run python -m pdb -m src $(MAP)

clean:
	find . \( -path './.venv*' -o -path './venv*' \) -prune -o \
		\( -name '__pycache__' -o -name '.pytest_cache' \
		   -o -name '*.py[co]' \) \
		-exec rm -rf {} +
	rm -rf .mypy_cache

lint:
	uv run flake8 . --exclude=.venv,venv
	uv run mypy . --exclude '(^|/)(\.venv|venv)/' $(MYPY_FLAGS)

lint-strict:
	uv run flake8 . --exclude=.venv,venv
	uv run mypy . --exclude '(^|/)(\.venv|venv)/' --strict

test:
	uv run pytest tests
