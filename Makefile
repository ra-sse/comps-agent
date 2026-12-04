.PHONY: test lint eval eval-holdout

test:
	uv run pytest

lint:
	uv run ruff check .

eval:
	uv run python -m eval.run_eval

eval-holdout:
	uv run python -m eval.run_holdout
