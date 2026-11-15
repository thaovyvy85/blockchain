.PHONY: setup run metrics register verify all

setup:
	python -m venv .venv && .venv/bin/pip install -r requirements.txt

run:
	bash pipeline/run_smartbugs.sh
	python pipeline/parse_results.py
	python pipeline/map_taxonomy.py

metrics:
	python pipeline/metrics.py
	python pipeline/compare.py
	python pipeline/hash_results.py

register:
	ape run scripts/deploy.py
	ape run scripts/register_results.py

verify:
	ape run scripts/verify_result.py

all: setup run metrics register verify
