"""Randomised soundness test.

Generates random cached functions (each reads a few inputs, sometimes behind a branch)
and random key functions over a small world of requests, users, tenants, headers and
query parameters, so that collisions are common. Every program is called on a random
sequence of requests. The oracle compares what the cache returned with what the
function would have computed for that request: a difference is a real LEAK (one caller
got another caller's value).

Claims tested
  1. Full library: every leak that happens is flagged no later than the leaking call.
  2. C1 alone (C2 switched off) is enough when keys are injective: 0 unflagged leaks.
     (C1 needs no colliding pair: it works from a single call.)
  3. C1 flags most buggy programs on their FIRST call, with few false alarms.
  4. Lossy keys (e.g. `v or ""`): C1 alone misses leaks; the full library catches them.
  5. Planted bugs in C1 (with C2 off) produce unflagged leaks.

python3 tests/fuzz_soundness.py [N] [--weakened]
"""
import itertools
import json
import os
import random
import sys
import time
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import keyed_values as kv                       # noqa: E402
import keyed_values.core as core                # noqa: E402

USERS = {1: ("ana", "admin"), 2: ("bo", "viewer"), 3: ("cy", "viewer")}
PATHS = ["/a", "/b"]
TENANTS = ["t1", "t2"]
HDR = ["Accept-Language", "Authorization", "X-Flag"]
HVALS = [None, "", "x", "y"]               # None = header missing
QVALS = [None, "1", "2"]

LEAVES = ["r.path", "r.user.id", "r.user.name", "r.user.role", "tenant",
          "r.headers.get('Accept-Language')", "r.headers.get('Authorization')",
          "r.headers.get('X-Flag')", "r.query.get('q')"]
KEY_EXTRA = ["r.query", "r.user"]          # whole objects


def make_world(rng, n):
    reqs = []
    for _ in range(n):
        uid = rng.choice(list(USERS))
        name, role = USERS[uid]
        headers = {h: v for h in HDR if (v := rng.choice(HVALS)) is not None}
        q = rng.choice(QVALS)
        reqs.append((NS(path=rng.choice(PATHS), user=NS(id=uid, name=name, role=role),
                        headers=headers, query={} if q is None else {"q": q}),
                     rng.choice(TENANTS)))
    return reqs


def gen_program(rng, lossy):
    reads = rng.sample(LEAVES, rng.randint(1, 3))
    branch = None
    if rng.random() < 0.35:
        cond = rng.choice(LEAVES)
        a, b = rng.choice(LEAVES), rng.choice(LEAVES)
        branch = (cond, a, b)
    key_parts = rng.sample(LEAVES + KEY_EXTRA, rng.randint(1, 3))
    # bias towards near-correct keys so both buggy and correct programs are common
    if rng.random() < 0.4:
        key_parts = list(dict.fromkeys(key_parts + reads + ([branch[0], branch[1], branch[2]] if branch else [])))
        if rng.random() < 0.5 and len(key_parts) > 1:
            key_parts.remove(rng.choice(key_parts))
    if rng.random() < 0.2 and "r.user.name" in key_parts:
        key_parts[key_parts.index("r.user.name")] = "r.user.id"
    lossy_part = None
    if lossy and key_parts:
        lossy_part = rng.choice(range(len(key_parts)))
    return reads, branch, key_parts, lossy_part


def compile_program(reads, branch, key_parts, lossy_part):
    body = ", ".join(reads)
    if branch:
        cond, a, b = branch
        body += f", ({a} if {cond} else {b})"
    kp = []
    for i, p in enumerate(key_parts):
        kp.append(f"(({p}) or '')" if i == lossy_part else p)
    kbody = ", ".join(kp)
    # read the tenant only where it is used (an unused read is a separate, known false-alarm source)
    pre_c = "    tenant = kv.read('tenant')\n" if "tenant" in body else ""
    pre_k = "    tenant = kv.read('tenant')\n" if "tenant" in kbody else ""
    src = (f"def comp(r, tenant_):\n{pre_c}    return ({body},)\n"
           f"def key(r, tenant_):\n{pre_k}    return ({kbody},)\n")
    ns = {"kv": kv}
    exec(src, ns)
    return ns["comp"], ns["key"], src


CURRENT = {"tenant": "t1"}
kv.source("tenant", lambda: CURRENT["tenant"])


def run_one(rng, world, prog, calls):
    comp, key, _ = compile_program(*prog)
    cache = kv.Cache("fz")
    f = kv.cached(key=key, cache=cache)(comp)
    kv.clear_violations()
    first_flag_at, first_c1_at, leak_at = None, None, None
    only_c2 = False
    for i in range(calls):
        r, ten = rng.choice(world)
        CURRENT["tenant"] = ten
        got = f(r, ten)
        kv.configure(mode="off")
        try:
            truth = comp(r, ten)
        finally:
            kv.configure(mode="warn")
        vs = kv.violations()
        if vs and first_flag_at is None:
            first_flag_at = i
        if any(v.kind == "coverage" for v in vs) and first_c1_at is None:
            first_c1_at = i
        if got != truth and leak_at is None:
            leak_at = i
            only_c2 = bool(vs) and all(v.kind == "consistency" for v in vs)
    return first_flag_at, first_c1_at, leak_at, only_c2


def full_world():
    """Every combination of inputs (2,304 requests): the ground truth for 'can it leak'."""
    out = []
    for path, uid, ten, q in itertools.product(PATHS, USERS, TENANTS, QVALS):
        for hv in itertools.product(HVALS, repeat=len(HDR)):
            name, role = USERS[uid]
            headers = {h: v for h, v in zip(HDR, hv) if v is not None}
            out.append((NS(path=path, user=NS(id=uid, name=name, role=role), headers=headers,
                           query={} if q is None else {"q": q}), ten))
    return out


FULL = full_world()


def can_leak(world, prog):
    """Exhaustive over all inputs: is there a pair of requests with equal key and different result?"""
    world = FULL
    comp, key, _ = compile_program(*prog)
    kv.configure(mode="off")
    try:
        seen = {}
        for r, ten in world:
            CURRENT["tenant"] = ten
            k = core.encode_key(key(r, ten))
            v = comp(r, ten)
            if k in seen and seen[k] != v:
                return True
            seen.setdefault(k, v)
        return False
    finally:
        kv.configure(mode="warn")


WEAKENINGS = {
    "identity too broad (any field covers its siblings)":
        lambda: kv.configure(identity_fields=(".id", ".name", ".role", ".path", "['q']")),
    "lossy key encoding (str-join, missing == empty)":
        lambda: setattr(core, "encode_key", lambda v: "|".join("" if x in (None, core.MISSING) else str(x)
                                                               for x in (v if isinstance(v, tuple) else (v,)))),
    "parent read covers children":
        lambda: setattr(core, "_covered", lambda dep, reads, whole: any(
            dep.split(".")[0] == k.split(".")[0] for k in list(reads) + list(whole))),
}


def experiment(n, seed, lossy, label):
    rng = random.Random(seed)
    world = make_world(rng, 24)
    stats = dict(programs=n, leaked=0, leaked_unflagged=0, flagged_late=0, buggy=0,
                 c1_first_call=0, c1_flagged=0, c1_false_alarm=0, calls=0,
                 leaks_caught_only_by_c2=0)
    t0 = time.time()
    for _ in range(n):
        prog = gen_program(rng, lossy)
        ff, fc1, leak, only_c2 = run_one(rng, world, prog, 12)
        stats["leaks_caught_only_by_c2"] += bool(leak is not None and only_c2)
        stats["calls"] += 12
        bug = can_leak(world, prog)
        stats["buggy"] += bug
        if leak is not None:
            stats["leaked"] += 1
            if ff is None:
                stats["leaked_unflagged"] += 1
            elif ff > leak:
                stats["flagged_late"] += 1
        if fc1 is not None:
            stats["c1_flagged"] += 1
            if not bug:
                stats["c1_false_alarm"] += 1
            if fc1 == 0 and bug:
                stats["c1_first_call"] += 1
    stats["seconds"] = round(time.time() - t0, 1)
    print(f"[{label}] {n} programs, {stats['buggy']} can leak, {stats['leaked']} leaked in the run: "
          f"unflagged {stats['leaked_unflagged']}, flagged late {stats['flagged_late']}; "
          f"C1 flagged {stats['c1_flagged']} (on first call {stats['c1_first_call']}, "
          f"false alarms {stats['c1_false_alarm']}); leaks caught only by C2 "
          f"{stats['leaks_caught_only_by_c2']}; {stats['seconds']} s")
    return stats


def C2_OFF():
    """Switch off both consistency checks (run-time pairs and synthesised pairs) so C1 is alone."""
    kv.configure(runtime_consistency=False, synthesize=False)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    n = int(args[0]) if args else 20000
    kv.configure(mode="warn")
    out = {}
    saved = (core.encode_key, core._covered, core._config["identity_fields"], core._fp)

    def restore():
        core.encode_key, core._covered, core._fp = saved[0], saved[1], saved[3]
        kv.configure(identity_fields=saved[2], runtime_consistency=True, synthesize=True)

    if "--weakened" in sys.argv:
        # C2 is switched off so that each planted bug in C1 is visible on its own
        for label, plant in WEAKENINGS.items():
            C2_OFF()
            plant()
            out[label] = experiment(n, 7, False, "planted, C2 off: " + label)
            restore()
        name = "fuzz_weakened.json"
        ok = all(s["leaked_unflagged"] + s["flagged_late"] > 0 for s in out.values())
    else:
        out["injective keys, full library"] = experiment(n, 1, False, "injective keys, full library")
        C2_OFF()
        out["injective keys, C1 alone"] = experiment(n, 1, False, "injective keys, C1 alone")
        out["lossy keys, C1 alone"] = experiment(n, 2, True, "lossy keys, C1 alone")
        restore()
        kv.configure(runtime_consistency=False)
        out["lossy keys, C1 + synthesised pairs (no run-time pairs)"] = experiment(
            n, 2, True, "lossy keys, C1 + synthesised pairs")
        restore()
        out["lossy keys, full library"] = experiment(n, 2, True, "lossy keys, full library")
        name = "fuzz_results.json"
        full_ok = all(out[k]["leaked_unflagged"] == 0 and out[k]["flagged_late"] == 0
                      for k in ("injective keys, full library", "lossy keys, full library",
                                "injective keys, C1 alone"))
        ok = full_ok and out["lossy keys, C1 alone"]["leaked_unflagged"] > 0
    with open(os.path.join(os.path.dirname(__file__), "..", "results", name), "w") as f:
        json.dump(out, f, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
