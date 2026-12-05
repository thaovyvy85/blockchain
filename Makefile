.PHONY: setup data run metrics config-hash merkle register verify all results convert tables figures

PY ?= python

setup:
	python -m venv .venv && .venv/bin/pip install -r requirements.txt

# Step 1 (needs data/smartbugs-curated at commit 230e649 and the .venv from `make setup`)
data:
	.venv/bin/python pipeline/prepare_data.py

run: data
	bash pipeline/run_smartbugs.sh
	python pipeline/parse_results.py
	python pipeline/map_taxonomy.py

metrics:
	python pipeline/metrics.py
	python pipeline/compare.py
	python pipeline/hash_results.py

# At M2, before the registered run: print the hash to register with label IS355-config-m2 (H9).
config-hash:
	python pipeline/config_hash.py

# After the registered run: Merkle root of all task logs (H8). Usage: make merkle [LOGS=results/raw]
merkle:
	python pipeline/merkle.py root --raw $(or $(LOGS),results/raw)

register:
	ape run scripts/deploy.py
	ape run scripts/register_results.py

verify:
	ape run scripts/verify_result.py

all: setup run metrics register verify

# ---------------------------------------------------------------------------------------------
# Week 5 results package. `make results` regenerates every table (results/tables) and figure
# (results/figures) from the long-format files in results/raw. Needs: pip install -r requirements-results.txt
# and, for `convert`, the outputs of `make run` / `make metrics` (results/status.csv, results/findings.csv).
# Gas and latency files are converted with scripts/to_results_kit.py after the measurements (see its docstring).
# ---------------------------------------------------------------------------------------------
results: tables figures

# pipeline outputs -> results/raw/T1-*.csv (set the run -> machine mapping that was really used)
convert:
	$(PY) scripts/to_results_kit.py t1 --machines 1=nhi,2=tram-anh,3=nguyen
	$(PY) scripts/t1_extra.py

tables:
	$(PY) scripts/aggregate.py runs    results/raw/T1-01_runs.csv --baseline none --stem T1-01
	$(PY) scripts/aggregate.py runs    results/raw/T1-04_runs.csv --baseline none --stem T1-04
	$(PY) scripts/aggregate.py runs    results/raw/T1-04_slither_runs.csv  --baseline slither-0.9.3   --stem T1-04_slither
	$(PY) scripts/aggregate.py runs    results/raw/T1-04_mythril_runs.csv  --baseline mythril-0.23.15 --stem T1-04_mythril
	$(PY) scripts/aggregate.py runs    results/raw/T1-03_slither_runs.csv  --baseline slither-0.9.3   --stem T1-03_slither
	$(PY) scripts/aggregate.py runs    results/raw/T1-03_mythril_runs.csv  --baseline mythril-0.23.15 --stem T1-03_mythril
	$(PY) scripts/aggregate.py runs    results/raw/T1-05_runs.csv --baseline aderyn-0.6.8 --stem T1-05
	$(PY) scripts/aggregate.py gas     results/raw/T5-01_gas.csv --gas-price-gwei 2 --stem T5-01
	$(PY) scripts/aggregate.py gas     results/raw/T5-04_gas.csv --gas-price-gwei 2 --stem T5-04
	$(PY) scripts/aggregate.py latency results/raw/T5-02_latency.csv

figures:
	cd scripts && $(PY) make_figures.py runs    ../results/raw/T1-04_runs.csv --metric time_s --baseline slither-0.9.3 --log
	cd scripts && $(PY) make_figures.py gas     ../results/raw/T5-04_gas.csv
	cd scripts && $(PY) make_figures.py latency ../results/raw/T5-02_latency.csv
