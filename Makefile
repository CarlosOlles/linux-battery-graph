install:
	pip install -e ".[dev]"

test:
	MPLBACKEND=Agg pytest

test-js:
	node --test tests/js/*.test.js

collect:
	battery-collect

graph:
	battery-graph

.PHONY: install test test-js collect graph
