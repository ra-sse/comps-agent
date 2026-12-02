.PHONY: test lint eval

test:
	uv run pytest

lint:
	uv run ruff check .

eval:
	uv run python -m eval.run_eval
