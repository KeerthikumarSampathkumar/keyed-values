"""Tests of the advisory-scan scripts on MADE-UP advisories only (no real advisory is read).
usage: python3 run_tests.py   (from the folder holding the scripts)"""
import csv
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage0_snapshot as s0
import stage1_filter as s1
import stage3_tabulate as s3
import stage2_show as s2

FAILS = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)) if (detail and not cond) else ""))
    if not cond:
        FAILS.append(name)


def adv(id_, published, summary, details, cwe=(), affected=(("npm", "foo"),), fixed=True, withdrawn=False):
    d = {"schema_version": "1.4.0", "id": id_, "published": published, "summary": summary, "details": details,
         "database_specific": {"cwe_ids": list(cwe), "severity": "MODERATE", "github_reviewed": True},
         "affected": [{"package": {"ecosystem": e, "name": n},
                       "ranges": [{"type": "ECOSYSTEM", "events": [{"introduced": "0"}] + ([{"fixed": "1.0.1"}] if fixed else [])}]} for e, n in affected]}
    if withdrawn:
        d["withdrawn"] = "2025-01-01T00:00:00Z"
    return d


def write_db(base, items):
    for d in items:
        y, m = d["published"][:4], d["published"][5:7]
        p = os.path.join(base, "advisories", "github-reviewed", y, m, d["id"])
        os.makedirs(p, exist_ok=True)
        json.dump(d, open(os.path.join(p, d["id"] + ".json"), "w"))
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@e", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@e")
    subprocess.run(["git", "init", "-q"], cwd=base, check=True)
    subprocess.run(["git", "add", "."], cwd=base, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "x"], cwd=base, check=True, env=env)
    return subprocess.run(["git", "-C", base, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def main():
    tmp = tempfile.mkdtemp(prefix="advtest_")
    db = os.path.join(tmp, "db")
    os.makedirs(db)
    items = [
        adv("GHSA-aaaa-0001", "2024-05-01T00:00:00Z", "Cache key omits tenant id", "responses are cached without the tenant"),
        adv("GHSA-bbbb-0002", "2023-02-01T00:00:00Z", "Information exposure", "plain text about something else", cwe=["CWE-524"]),
        adv("GHSA-cccc-0003", "2025-03-01T00:00:00Z", "Shared cache leak", "private data stored in a shared cache", cwe=["CWE-524"]),
        adv("GHSA-dddd-0004", "2024-06-01T00:00:00Z", "Cache cleared on restart", "the cache is cleared when the service restarts"),
        adv("GHSA-eeee-0005", "2024-06-02T00:00:00Z", "Data visible", "a response is served to other users by mistake"),
        adv("GHSA-ffff-0006", "2024-06-03T00:00:00Z", "Cache key omits user", "cache key omits the user", withdrawn=True),
        adv("GHSA-gggg-0007", "2021-12-31T00:00:00Z", "Cache key omits user", "old advisory"),
        adv("GHSA-hhhh-0008", "2022-01-01T00:00:00Z", "Cache key omits role", "both ecosystems", affected=(("npm", "x"), ("PyPI", "y"))),
        adv("GHSA-iiii-0009", "2026-01-01T00:00:00Z", "Cache key omits role", "no fix yet", fixed=False),
        adv("GHSA-jjjj-0010", "2024-01-01T00:00:00Z", "Cache poison", "Result is cache-key dependent: cache_key and cache key and cache/key"),
        adv("GHSA-kkkk-0011", "2024-01-02T00:00:00Z", "Memoized results", "the memoized function returns another user's data"),
        adv("GHSA-llll-0012", "2024-01-03T00:00:00Z", "Caching layer", "the layer fails to include the locale in the key"),
    ]
    for i in range(450):
        items.append(adv("GHSA-syn%03d-0000" % i, "2024-07-%02dT00:00:00Z" % (1 + i % 28), "Cache key omits user %d" % i, "synthetic",
                         affected=(("Go", "mod%d" % (i % 30)),)))
    commit = write_db(db, items)

    # ---- stage 0
    out = os.path.join(tmp, "out")
    try:
        s0.main([db, out])
        check("s0 refuses a snapshot that is not the pinned commit", False)
    except SystemExit as e:
        check("s0 refuses a snapshot that is not the pinned commit", "REFUSING" in str(e))
    rows = s0.main([db, out, "--expect-commit", commit])
    ids = {r["id"] for r in rows}
    check("s0 excludes withdrawn and pre-2022", "GHSA-ffff-0006" not in ids and "GHSA-gggg-0007" not in ids)
    check("s0 includes boundary date 2022-01-01", "GHSA-hhhh-0008" in ids)
    R = {r["id"]: r for r in rows}
    check("s0 population count (12 - 2 excluded + 450)", len(rows) == 460, len(rows))
    check("s0 ecosystems and packages for multi-ecosystem record", R["GHSA-hhhh-0008"]["ecosystems"] == "npm|PyPI" and R["GHSA-hhhh-0008"]["packages"] == "npm:x|PyPI:y", R["GHSA-hhhh-0008"])
    check("s0 has_fixed_version true/false", R["GHSA-aaaa-0001"]["has_fixed_version"] is True and R["GHSA-iiii-0009"]["has_fixed_version"] is False)
    den = list(csv.DictReader(open(os.path.join(out, "denominators.csv"))))
    d = {(r["ecosystem"], r["year"]): (int(r["advisories"]), int(r["distinct_packages"])) for r in den}
    check("s0 denominators: Go 2024 = 450 advisories, 30 packages", d.get(("Go", "2024")) == (450, 30), d.get(("Go", "2024")))
    check("s0 denominators count multi-ecosystem record in each", d.get(("PyPI", "2022")) == (1, 1) and d.get(("npm", "2022")) == (1, 1), d)

    # ---- stage 1
    cands, read = s1.main(db, os.path.join(out, "advisories.csv"), out)
    C = dict(cands)
    check("s1 text pattern (b)", C.get("GHSA-aaaa-0001") == "b")
    check("s1 CWE-524 alone is a candidate (a)", C.get("GHSA-bbbb-0002") == "a")
    check("s1 both (ab)", C.get("GHSA-cccc-0003") == "ab")
    check("s1 cache without scope, and scope without cache, are not candidates", "GHSA-dddd-0004" not in C and "GHSA-eeee-0005" not in C)
    check("s1 'cache key', 'cache_key', 'cache-key' match", C.get("GHSA-jjjj-0010") == "b")
    check("s1 memoiz + another user's", C.get("GHSA-kkkk-0011") == "b")
    check("s1 'fails to include'", C.get("GHSA-llll-0012") == "b")
    check("s1 withdrawn / pre-2022 never candidates", "GHSA-ffff-0006" not in C and "GHSA-gggg-0007" not in C)
    check("s1 literal pattern: 'cache/key' matches because [ -_] is a character range (documented in addendum)", bool(s1.SCOPE_RX.search("cache/key")) and bool(s1.SCOPE_RX.search("cache key")) and bool(s1.SCOPE_RX.search("cache-key")) and bool(s1.SCOPE_RX.search("cache_key")))
    check("s1 read cap is 400 and includes every (a) candidate", len(read) == 400 and {"GHSA-bbbb-0002", "GHSA-cccc-0003"} <= read, len(read))
    read2 = s1.choose_read_set(cands)
    check("s1 read set deterministic for the same seed", read2 == read)
    check("s1 read set differs for another seed", s1.choose_read_set(cands, seed=1) != read)
    small = [(i, r) for i, r in cands][:50]
    check("s1 at or under cap: everything is read", s1.choose_read_set(small) == {i for i, _ in small})

    # ---- stage 2 helper
    txt = s2.batch(db, out, 1, 25)
    check("s2 batch header and size", txt.startswith("BATCH 1 of 16 (25 candidates)"), txt[:60])
    long_id = "GHSA-long-0001"
    items2 = [adv(long_id, "2024-01-01T00:00:00Z", "Cache key omits x", "A" * 3000)]
    db2 = os.path.join(tmp, "db2"); os.makedirs(db2)
    c2 = write_db(db2, items2)
    out2 = os.path.join(tmp, "out2"); s0.main([db2, out2, "--expect-commit", c2]); s1.main(db2, os.path.join(out2, "advisories.csv"), out2)
    t2 = s2.batch(db2, out2, 1)
    check("s2 details cut at 1,500 characters", ("A" * 1500) in t2 and ("A" * 1501) not in t2)

    # ---- stage 3
    t = os.path.join(tmp, "tab")
    os.makedirs(t)

    def scenario(ks_specs, extra_labels=()):
        adv_rows, cand_rows, lab_rows = [], [], []
        for n, (year, eco, pkg, label, kind, om) in enumerate(ks_specs):
            i = "GHSA-t%03d" % n
            adv_rows.append(dict(id=i, published="%s-06-01T00:00:00Z" % year, year=year, ecosystems=eco, packages="%s:%s" % (eco, pkg), cwe_ids="", severity="", has_fixed_version="True", path=""))
            cand_rows.append(dict(id=i, reason="b", in_read_set="True"))
            lab_rows.append(dict(id=i, label=label, kind=kind, omitted=om, note=""))
        return adv_rows, cand_rows, lab_rows + list(extra_labels)

    specs = []
    for y in ("2023", "2024", "2025"):
        for k in range(5):
            specs.append((y, "npm", "n%s%d" % (y, k), "K", "leak", "tenant" if k % 2 == 0 else "user"))
    for k in range(3):
        specs.append(("2024", "PyPI", "p%d" % k, "S", "leak", "header"))
    specs += [("2024", "npm", "z1", "N", "", ""), ("2024", "npm", "z2", "U", "", "")]
    a, c, l = scenario(specs)
    res = s3.compute(a, c, l)
    check("s3 KS count and packages", res["ks_advisories"] == 18 and res["ks_packages"] == 18, (res["ks_advisories"], res["ks_packages"]))
    check("s3 PyPI share 3/18 and rule 1 false", abs(res["pypi_share"] - 3 / 18) < 1e-9 and res["rules"]["1_python_relevant (PyPI >= 30% of KS packages)"] is False)
    check("s3 rule 2 lists npm only (15 >= 10; PyPI 3)", res["rules"]["2_static_rule_ecosystems (>=10 KS packages)"] == ["npm"])
    check("s3 rule 3 recurring true", res["rules"]["3_recurring (2023,2024,2025 each >=5 KS advisories)"] is True)
    check("s3 rule 4 top 3 omitted inputs", res["rules"]["4_top3_omitted_inputs"] == ["tenant", "user", "header"], res["rules"]["4_top3_omitted_inputs"])
    check("s3 rule 5 false (18 < 40), rule 6 false (rule 2 holds)", res["rules"]["5_dataset_worth_releasing (KS>=40 and >=20 packages)"] is False and res["rules"]["6_no_strong_signal (none of rules 1,2,5)"] is False)
    check("s3 U share = 1/20", abs(res["u_share"] - 1 / 20) < 1e-9)
    check("s3 per-1000 normaliser", res["ks_per_1000_reviewed_by_year"]["2023"] == round(1000 * 5 / 5, 2), res["ks_per_1000_reviewed_by_year"])
    a, c, l = scenario([("2024", "npm", "q1", "K", "leak", "user")] * 1 + [("2023", "Go", "g1", "N", "", "")])
    r2 = s3.compute(a, c, l)
    check("s3 weak scenario: rule 6 true", r2["rules"]["6_no_strong_signal (none of rules 1,2,5)"] is True and r2["rules"]["3_recurring (2023,2024,2025 each >=5 KS advisories)"] is False)
    a, c, l = scenario(specs)
    r3 = s3.compute(a, c, l[:-2])
    check("s3 reports missing labels instead of hiding them", len(r3["labels_missing"]) == 2, r3["labels_missing"])
    ids_pool = {"GHSA-x%03d" % i for i in range(100)}
    s_a = s3.reviewer_sample(ids_pool)
    check("s3 reviewer sample: 20 ids, deterministic, subset", len(s_a) == 20 and s_a == s3.reviewer_sample(ids_pool) and set(s_a) <= ids_pool)
    # full main() round trip
    for name, rows_, fields in (("advisories.csv", a, ["id", "published", "year", "ecosystems", "packages", "cwe_ids", "severity", "has_fixed_version", "path"]),
                                ("candidates.csv", c, ["id", "reason", "in_read_set"]), ("labels.csv", l, ["id", "label", "kind", "omitted", "note"])):
        with open(os.path.join(t, name), "w", newline="") as f:
            w = csv.DictWriter(f, fields)
            w.writeheader()
            w.writerows(rows_)
    open(os.path.join(t, "denominators.csv"), "w").write("ecosystem,year,advisories,packages\n")
    import io
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        s3.main(t)
    check("s3 main writes tables, ks list, reviewer files", all(os.path.exists(os.path.join(t, f)) for f in ("tables.md", "ks_advisories.csv", "reviewer_sample.csv", "reviewer_answer_key.csv")))
    print("\nRESULT:", "ALL PASSED" if not FAILS else "FAILED: %s" % FAILS)
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
