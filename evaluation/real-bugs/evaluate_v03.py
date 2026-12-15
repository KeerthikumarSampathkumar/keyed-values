"""Score Keyed Values 0.3 (frozen) against 0.2 (frozen) on the third set (10 new bugs), the 14
held-out bugs and the 21 design bugs, with the pattern-rule baselines, and apply the pass bar
written in THIRD_SET_METHOD.md before any third-set case was seen.
    python3 evaluation/real-bugs/evaluate_v03.py"""
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import keyed_values.core as v03            # noqa: E402
import keyed_values.core_v02 as v02        # noqa: E402
import evaluate_v02 as ev                  # noqa: E402
import cases_third as third                # noqa: E402


def frozen(fname):
    for line in open(os.path.join(HERE, fname)):
        h, path = line.split()
        p = path if os.path.isabs(path) else (os.path.join(HERE, path) if "/" not in path else os.path.join(ROOT, path))
        if hashlib.sha256(open(p, "rb").read()).hexdigest() != h:
            print("changed since freeze:", path)
            return False
    return True


def main():
    if not all(frozen(f) for f in ("FROZEN_v02.sha256", "FROZEN_v03.sha256", "third_set.sha256")):
        print("refusing to score")
        return 1
    for m in (v02, v03):
        m.configure(mode="warn")
    res = {}
    for set_name, casemod in (("third set 10", third), ("held-out 14", ev.heldout), ("original 21", ev.original)):
        res[set_name] = {"baselines": ev.baselines(casemod)}
        for label, mod in (("0.2 (frozen)", v02), ("0.3 (frozen)", v03)):
            rows = ev.score(mod, casemod)
            res[set_name][label] = {"summary": ev.summary(rows), "cases": rows}
        print(f"\n######## {set_name}   baselines: {res[set_name]['baselines']}")
        for label in ("0.2 (frozen)", "0.3 (frozen)"):
            print(f"== {label}: {res[set_name][label]['summary']}")
        a = {r["id"]: r for r in res[set_name]["0.2 (frozen)"]["cases"]}
        for r in res[set_name]["0.3 (frozen)"]["cases"]:
            b = a[r["id"]]
            mark = "" if (r["verdict"], r["false_alarm_on_fix"]) == (b["verdict"], b["false_alarm_on_fix"]) else "   <- differs from 0.2"
            print(f"   {r['id']:12} 0.3: {r['verdict']:28} {'FIX FLAGGED' if r['false_alarm_on_fix'] else '':11}"
                  f" | 0.2: {b['verdict']:28} {'FIX FLAGGED' if b['false_alarm_on_fix'] else ''}{mark}")
            if r["false_alarm_on_fix"]:
                print("        ", r["fix_messages"][0][:240])
    t = res["third set 10"]["0.3 (frozen)"]["summary"]
    n = t["cases"]
    best_rule = max(res["third set 10"]["baselines"]["identity_rule"]["caught"],
                    res["third set 10"]["baselines"]["all_arguments_rule"]["caught"],
                    res["third set 10"]["baselines"]["either_rule"]["caught"])
    lost = [r["id"] for s in ("held-out 14", "original 21")
            for r, q in zip(res[s]["0.3 (frozen)"]["cases"], res[s]["0.2 (frozen)"]["cases"])
            if q["caught"] and not r["caught"]]
    bar = {
        "caught >= 80%": (t["caught"], math.ceil(0.8 * n), t["caught"] >= math.ceil(0.8 * n)),
        "false alarms <= 1 per 10 fixes": (t["false_alarms_on_fix"], math.ceil(n / 10), t["false_alarms_on_fix"] <= math.ceil(n / 10)),
        "beats the better pattern rule": (t["caught"], best_rule, t["caught"] > best_rule),
        "no earlier bug lost vs 0.2": (lost, [], not lost),
    }
    kill = t["caught"] < 0.6 * n or t["caught"] <= best_rule
    print("\nPASS BAR (third set):")
    for k, v in bar.items():
        print(f"  {k:34} {v[0]!s:>6}  needed {v[1]!s:>4}  {'met' if v[2] else 'NOT MET'}")
    print("  kill condition:", "TRIGGERED" if kill else "not triggered")
    res["pass_bar"] = {k: {"value": v[0], "needed": v[1], "met": v[2]} for k, v in bar.items()}
    res["kill"] = kill
    out = {s: ({k: v for k, v in b.items()} if isinstance(b, dict) else b) for s, b in res.items()}
    json.dump(out, open(os.path.join(HERE, "results_v03.json"), "w"), indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
