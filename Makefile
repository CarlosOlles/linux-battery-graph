install:
	pip install -e ".[dev]"

test:
	MPLBACKEND=Agg pytest

collect:
	battery-collect

graph:
	battery-graph

.PHONY: install test collect graph
