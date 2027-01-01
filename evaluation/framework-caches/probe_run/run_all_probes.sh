#!/bin/bash
# Driver (declared in PLAN_ADDENDUM4.md): runs the committed serve_and_probe.py once per app.
S=/tmp/fc_v4/kv/evaluation/framework-caches; OUT=/tmp/fc_probe/results/probes; port=4200
while IFS=$'\t' read -r id ver eco cwd cmd; do
  port=$((port+1)); [ -n "$ONLY" ] && [ "$ONLY" != "$id" ] && continue
  python3 $S/serve_and_probe.py --package "$id" --version "$ver" --eco "$eco" --cwd "$cwd" --cmd "$cmd" --port $port --out $OUT > /tmp/fc_probe/last_$port.txt 2>&1
  echo "$id done: $(grep -c . /tmp/fc_probe/last_$port.txt) lines"
done < /tmp/fc_probe/apps.tsv
