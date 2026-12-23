"""Score Keyed Values 0.4.2 (frozen) on the fourth set (see FOURTH_SET_METHOD.md) and apply the pass bar written there
before any case was drawn. Run from the repository root:
    python3 evaluation/real-bugs/evaluate_v04.py
It refuses to run if the library, the method, the draw, the cases or this script differ from the hashes in
FOURTH_SET_FROZEN.sha256 (written before any scoring)."""
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import keyed_values.core as core            # noqa: E402
import evaluate_v02 as ev                   # noqa: E402
import cases_third as third                 # noqa: E402
import cases_fourth as fourth               # noqa: E402
import cases_fourth_out as fourth_out       # noqa: E402


def frozen(fname):
    ok = True
    for line in open(os.path.join(HERE, fname)):
        h, path = line.split()
        p = os.path.join(ROOT, path) if path.startswith("keyed_values/") else os.path.join(HERE, path)
        if hashlib.sha256(open(p, "rb").read()).hexdigest() != h:
            print("changed since freeze:", path)
            ok = False
    return ok


def main():
    if not frozen("FOURTH_SET_FROZEN.sha256"):
        print("refusing to score")
        return 1
    core.configure(mode="warn")
    res = {}
    rows = ev.score(core, fourth)
    res["in_scope"] = {"summary": ev.summary(rows), "cases": rows, "baselines": ev.baselines(fourth)}
    orows = ev.score(core, fourth_out)
    res["out_of_scope"] = {"summary": ev.summary(orows), "cases": orows, "baselines": ev.baselines(fourth_out)}
    earlier = {}
    for name, mod in (("original 21", ev.original), ("held-out 14", ev.heldout), ("third 10", third)):
        earlier[name] = ev.summary(ev.score(core, mod))
    res["earlier_sets_rerun"] = earlier

    t = res["in_scope"]["summary"]
    n = t["cases"]
    b = res["in_scope"]["baselines"]
    best_rule = max(b["identity_rule"]["caught"], b["all_arguments_rule"]["caught"], b["either_rule"]["caught"])
    expected_earlier = {"original 21": 21, "held-out 14": 14, "third 10": 10}
    lost = [k for k, v in earlier.items() if v["caught"] < expected_earlier[k]]
    bar = {
        "caught >= 80%": (t["caught"], math.ceil(0.8 * n), t["caught"] >= math.ceil(0.8 * n)),
        "false alarms <= 1 per 10 fixes": (t["false_alarms_on_fix"], math.ceil(n / 10), t["false_alarms_on_fix"] <= math.ceil(n / 10)),
        "beats the better pattern rule": (t["caught"], best_rule, t["caught"] > best_rule),
        "no earlier bug lost": (lost, [], not lost),
    }
    kill = t["caught"] < 0.6 * n or t["caught"] <= best_rule
    print("IN SCOPE:", t, "baselines:", b)
    for r in rows:
        print(f"   {r['id']:8} {r['verdict']:28} {'FIX FLAGGED' if r['false_alarm_on_fix'] else ''}")
        if r["false_alarm_on_fix"]:
            print("        ", r["fix_messages"][0][:240])
    print("OUT OF SCOPE (no pass bar):", res["out_of_scope"]["summary"], "baselines:", res["out_of_scope"]["baselines"])
    for r in orows:
        print(f"   {r['id']:8} {r['verdict']:28} {'FIX FLAGGED' if r['false_alarm_on_fix'] else ''}")
    print("EARLIER SETS RERUN:", earlier)
    print("\nPASS BAR (fourth set, in scope):")
    for k, v in bar.items():
        print(f"  {k:34} {v[0]!s:>6}  needed {v[1]!s:>4}  {'met' if v[2] else 'NOT MET'}")
    print("  kill condition:", "TRIGGERED" if kill else "not triggered")
    res["pass_bar"] = {k: {"value": v[0], "needed": v[1], "met": v[2]} for k, v in bar.items()}
    res["kill"] = kill
    json.dump(res, open(os.path.join(HERE, "results_v04.json"), "w"), indent=1, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
