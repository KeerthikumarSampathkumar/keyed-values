#!/bin/bash
# Re-runs every reproduction. Clones are the pinned commits from results/clone_log_final.csv, at /tmp/v82/clones.
cd "$(dirname "$0")"; mkdir -p out
export NODE_PATH="$PWD/node_modules" DATABRICKS_API_BASE=http://127.0.0.1:1 DATABRICKS_API_KEY=made-up-key
for f in r_*.ts; do n=${f%.ts}; timeout 90 bun run $f > out/$n.txt 2>&1; echo "exit $?" >> out/$n.txt; done
for f in r_*.py; do n=${f%.py}; timeout 90 python3 $f > out/$n.txt 2>&1; echo "exit $?" >> out/$n.txt; done
for f in r_*.cjs; do n=${f%.cjs}; timeout 90 node $f > out/$n.txt 2>&1; echo "exit $?" >> out/$n.txt; done
