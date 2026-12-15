"""Score Keyed Values 0.1 (frozen) and the post-hoc 0.1-lenient variant on the 21 cases,
against two pattern-rule baselines.   python3 evaluation/real-bugs/evaluate.py
Kept as the 0.1 scorer of record. Since 0.2 the frozen 0.1 core lives in keyed_values/core_v01.py
(same sha256 as the original freeze). evaluate_v02.py scores 0.1, 0.1-lenient and 0.2 on both sets."""
import ast
import hashlib
import inspect
import json
import os
import re
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import keyed_values.core_v01 as core  # noqa: E402
import cases as _cases               # noqa: E402
kv = core
_cases.kv = core
CASES = _cases.CASES

IDENTITY = re.compile(r"\b(user|tenant|org|space|site|role|auth\w*|session|principal|share|scope|account|viewer|end_user\w*)", re.I)


def frozen_ok():
    for line in open(os.path.join(HERE, "FROZEN_v01.sha256")):
        h, path = line.split()
        if hashlib.sha256(open(os.path.join(ROOT, path), "rb").read()).hexdigest() != h:
            return False
    return True


def run(case, version, scenario):
    fn, key = case[version]
    cache = kv.Cache(case["id"], shared=case["shared"])
    wrapped = kv.cached(key=key, cache=cache, ignore=case["ignore"])(fn)
    kv.clear_violations()
    for args in case[scenario]:
        if version == "after" and case["bypass"] and case["bypass"](*args):
            fn(*args)
        else:
            wrapped(*args)
    return sorted({v.kind for v in kv.violations()}), [str(v) for v in kv.violations()]


def _body(f):
    """Source of a function without its `def` line (a pattern rule looks at the expressions)."""
    lines = textwrap.dedent(inspect.getsource(f)).splitlines()
    return "\n".join(lines[1:])


def b1(case):
    """Identity pattern rule: identity words used by the computation but absent from the key."""
    fn, key = case["before"]
    used = {m.lower() for m in IDENTITY.findall(_body(fn))}
    keyed = {m.lower() for m in IDENTITY.findall(_body(key))}
    return bool(used - keyed)


def b2(case):
    """All-arguments rule: a parameter of the cached function not mentioned in the key."""
    fn, key = case["before"]
    params = list(inspect.signature(fn).parameters)
    tree = ast.parse(textwrap.dedent(inspect.getsource(key)))
    body_names = {n.id for stmt in tree.body[0].body for n in ast.walk(stmt) if isinstance(n, ast.Name)}
    return any(p not in body_names for p in params)


def score(variant):
    rows = []
    for c in CASES:
        bs, bs_msg = run(c, "before", "single")
        bp, _ = run(c, "before", "pair")
        as_, as_msg = run(c, "after", "single")
        ap, ap_msg = run(c, "after", "pair")
        if "coverage" in bs:
            verdict = "caught: C1, single call"
        elif "private" in bs:
            verdict = "caught: C3, single call"
        elif bp:
            verdict = "caught: " + "+".join("C2" if k == "consistency" else k for k in bp) + ", pair only"
        else:
            verdict = "missed"
        false_alarm = bool(as_ or ap)
        rows.append({"id": c["id"], "project": c["project"], "commit": c["commit"],
                     "verdict": verdict, "caught": verdict != "missed",
                     "false_alarm_on_fix": false_alarm,
                     "before_single": bs_msg[:2], "after_messages": (as_msg + ap_msg)[:2],
                     "baseline_identity_rule": b1(c), "baseline_all_arguments_rule": b2(c),
                     "notes": c.get("notes", "")})
    return rows


def summary(rows):
    return {"caught": sum(r["caught"] for r in rows),
            "caught_by_C1_single_call": sum(r["verdict"].startswith("caught: C1") for r in rows),
            "caught_C3_single_call": sum(r["verdict"].startswith("caught: C3") for r in rows),
            "caught_pair_only": sum("pair only" in r["verdict"] for r in rows),
            "missed": sum(not r["caught"] for r in rows),
            "false_alarms_on_fix": sum(r["false_alarm_on_fix"] for r in rows),
            "baseline_identity_rule": sum(r["baseline_identity_rule"] for r in rows),
            "baseline_all_arguments_rule": sum(r["baseline_all_arguments_rule"] for r in rows)}


def main():
    if not frozen_ok():
        print("library differs from FROZEN_v01.sha256; refusing to score")
        return 1
    kv.configure(mode="warn")
    out = {}
    out["0.1 (frozen)"] = score("frozen")
    saved = core._used_reads
    core._used_reads = lambda key_rec, key_value: dict(key_rec.reads)    # lenient: any key read covers
    out["0.1-lenient (post hoc)"] = score("lenient")
    core._used_reads = saved
    res = {k: {"summary": summary(v), "cases": v} for k, v in out.items()}

    def on_fix(rule, c):
        d = dict(c)
        d["before"] = c["after"]
        return rule(d)
    b1b = [b1(c) for c in CASES]
    b2b = [b2(c) for c in CASES]
    b1a = [on_fix(b1, c) for c in CASES]
    b2a = [on_fix(b2, c) for c in CASES]
    res["baselines"] = {
        "identity_rule": {"caught": sum(b1b), "false_alarms_on_fix": sum(b1a)},
        "all_arguments_rule": {"caught": sum(b2b), "false_alarms_on_fix": sum(b2a)},
        "either_rule": {"caught": sum(a or b for a, b in zip(b1b, b2b)),
                        "false_alarms_on_fix": sum(a or b for a, b in zip(b1a, b2a))}}
    print("== baselines:", res["baselines"])
    for k, v in res.items():
        if k == "baselines":
            continue
        print(f"== {k}: {v['summary']}")
        for r in v["cases"]:
            print(f"  {r['id']:12} {r['verdict']:28} fix false alarm: {'YES' if r['false_alarm_on_fix'] else 'no '}"
                  f"  B1 {'Y' if r['baseline_identity_rule'] else '-'}  B2 {'Y' if r['baseline_all_arguments_rule'] else '-'}")
            if r["false_alarm_on_fix"]:
                print(f"      {r['after_messages'][0][:170]}")
    with open(os.path.join(HERE, "results.json"), "w") as f:
        json.dump(res, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
