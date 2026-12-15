"""Score Keyed Values 0.1 (frozen), 0.1-lenient (post hoc) and 0.2 (frozen) on the original 21
cases and the 14 held-out cases, with the two pattern-rule baselines.
    python3 evaluation/real-bugs/evaluate_v02.py"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import keyed_values.core_v02 as v02        # noqa: E402
import keyed_values.core_v01 as v01        # noqa: E402
import cases as original                   # noqa: E402
import cases_heldout as heldout            # noqa: E402
from evaluate import b1, b2                # noqa: E402


def frozen(fname):
    for line in open(os.path.join(HERE, fname)):
        h, path = line.split()
        if hashlib.sha256(open(os.path.join(ROOT, path), "rb").read()).hexdigest() != h:
            return False
    return True


def run(mod, casemod, case, version, scenario):
    casemod.kv = mod
    for name, getter in case.get("sources", {}).items():
        mod.source(name, getter)
    heldout.DYN["department"] = "sales"
    fn, key = case[version]
    wrapped = mod.cached(key=key, cache=mod.Cache(case["id"], shared=case["shared"]), ignore=case["ignore"])(fn)
    mod.clear_violations()
    for step in case[scenario]:
        if isinstance(step, str):               # environment change between calls
            k, v = step[4:].split("=")
            heldout.DYN[k] = v
            continue
        if version == "after" and case["bypass"] and case["bypass"](*step):
            fn(*step)
        else:
            wrapped(*step)
    return sorted({v.kind for v in mod.violations()}), [str(v) for v in mod.violations()]


def score(mod, casemod):
    rows = []
    for c in casemod.CASES:
        bs, bs_msg = run(mod, casemod, c, "before", "single")
        bp, _ = run(mod, casemod, c, "before", "pair")
        as_, a1 = run(mod, casemod, c, "after", "single")
        ap, a2 = run(mod, casemod, c, "after", "pair")
        if "coverage" in bs:
            verdict = "C1, single call"
        elif "private" in bs:
            verdict = "C3, single call"
        elif "consistency" in bs:
            verdict = "C2 synthesised, single call"
        elif bp:
            verdict = "C2, pair only"
        else:
            verdict = "missed"
        rows.append({"id": c["id"], "commit": c["commit"], "verdict": verdict,
                     "single_call": verdict.endswith("single call"), "caught": verdict != "missed",
                     "false_alarm_on_fix": bool(as_ or ap), "fix_messages": (a1 + a2)[:2],
                     "before_messages": bs_msg[:2], "notes": c.get("notes", "")})
    return rows


def summary(rows):
    return {"cases": len(rows), "caught": sum(r["caught"] for r in rows),
            "single_call": sum(r["single_call"] for r in rows),
            "pair_only": sum(r["verdict"] == "C2, pair only" for r in rows),
            "missed": sum(not r["caught"] for r in rows),
            "false_alarms_on_fix": sum(r["false_alarm_on_fix"] for r in rows)}


def baselines(casemod):
    def on_fix(rule, c):
        d = dict(c)
        d["before"] = c["after"]
        return rule(d)
    out = {}
    for name, rule in (("identity_rule", b1), ("all_arguments_rule", b2)):
        out[name] = {"caught": sum(rule(c) for c in casemod.CASES),
                     "false_alarms_on_fix": sum(on_fix(rule, c) for c in casemod.CASES)}
    out["either_rule"] = {"caught": sum(b1(c) or b2(c) for c in casemod.CASES),
                          "false_alarms_on_fix": sum(on_fix(b1, c) or on_fix(b2, c) for c in casemod.CASES)}
    return out


def main():
    if not (frozen("FROZEN_v01.sha256") and frozen("FROZEN_v02.sha256")):
        print("library files differ from the frozen hashes; refusing to score")
        return 1
    for m in (v01, v02):
        m.configure(mode="warn")
    res = {}
    for set_name, casemod in (("held-out 14", heldout), ("original 21", original)):
        res[set_name] = {"baselines": baselines(casemod)}
        res[set_name]["0.1 (frozen)"] = score(v01, casemod)
        saved = v01._used_reads
        v01._used_reads = lambda key_rec, key_value: dict(key_rec.reads)
        res[set_name]["0.1-lenient (post hoc)"] = score(v01, casemod)
        v01._used_reads = saved
        res[set_name]["0.2 (frozen)"] = score(v02, casemod)
    for set_name, block in res.items():
        print(f"\n######## {set_name}")
        print("baselines:", block["baselines"])
        for ver in ("0.1 (frozen)", "0.1-lenient (post hoc)", "0.2 (frozen)"):
            rows = block[ver]
            print(f"== {ver}: {summary(rows)}")
            if ver == "0.2 (frozen)":
                for r in rows:
                    flag = "FIX FLAGGED" if r["false_alarm_on_fix"] else ""
                    print(f"   {r['id']:12} {r['verdict']:30} {flag}")
                    if r["false_alarm_on_fix"]:
                        print(f"        {r['fix_messages'][0][:200]}")
    out = {s: {k: (v if k == "baselines" else {"summary": summary(v), "cases": v}) for k, v in b.items()}
           for s, b in res.items()}
    with open(os.path.join(HERE, "results_v02.json"), "w") as f:
        json.dump(out, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
