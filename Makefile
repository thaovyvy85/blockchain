.PHONY: setup data run metrics config-hash merkle register verify all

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
