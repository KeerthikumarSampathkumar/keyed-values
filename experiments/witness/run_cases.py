"""Experiment: score the witness variant on the 35 real bugs, next to frozen 0.2.
    python3 experiments/witness/run_cases.py"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
EV = os.path.join(ROOT, "evaluation", "real-bugs")
sys.path.insert(0, ROOT)
sys.path.insert(0, EV)
import keyed_values.core as v02                        # noqa: E402
import evaluate_v02 as ev                              # noqa: E402

spec = importlib.util.spec_from_file_location("keyed_values.core_witness",
                                              os.path.join(HERE, "core_witness.py"))
w = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = w
spec.loader.exec_module(w)

out = {}
for mod in (v02, w):
    mod.configure(mode="warn")
for set_name, casemod in (("held-out 14", ev.heldout), ("original 21", ev.original)):
    out[set_name] = {}
    for label, mod in (("0.2 (frozen)", v02), ("witness (experiment)", w)):
        rows = ev.score(mod, casemod)
        out[set_name][label] = {"summary": ev.summary(rows), "cases": rows}
        print(f"{set_name:12} {label:22} {ev.summary(rows)}")
    a = {r["id"]: r for r in out[set_name]["0.2 (frozen)"]["cases"]}
    for r in out[set_name]["witness (experiment)"]["cases"]:
        b = a[r["id"]]
        if (r["verdict"], r["false_alarm_on_fix"]) != (b["verdict"], b["false_alarm_on_fix"]):
            print(f"   changed {r['id']}: {b['verdict']}/{'FA' if b['false_alarm_on_fix'] else '-'}"
                  f" -> {r['verdict']}/{'FA' if r['false_alarm_on_fix'] else '-'}")
        if r["false_alarm_on_fix"]:
            print(f"   still flagged {r['id']}: {r['fix_messages'][0][:260]}")
json.dump(out, open(os.path.join(HERE, "results_cases.json"), "w"), indent=1)
