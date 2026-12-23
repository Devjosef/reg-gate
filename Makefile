.PHONY: test eval

test:
	python tests/test_harness.py

eval:
	python evals/run_evals.py
