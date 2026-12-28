"""Acceptance tests for the trace check (rule R4): python3 tests/test_traces.py
Written before keyed_values/traces.py; expectations come from evaluation/traces/PLAN.md."""
import io
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
from keyed_values import traces  # noqa: E402

DIR = os.path.join(os.path.dirname(__file__), "traces")
R = []


def t(name, cond):
    R.append((name, bool(cond)))


def run(name, groups=()):
    return traces.check_model(traces.load(os.path.join(DIR, name + ".json")), allow_groups=groups)


def sev(findings, level):
    return [f for f in findings if f.severity == level]


# --- The plan's table -------------------------------------------------------
for case in ("gptcache_712_before", "upstash_2_before", "higress_5589_before"):
    f = run(case)
    t(f"{case}: exactly one warning", len(sev(f, "warning")) == 1 and len(f) == 1)
    t(f"{case}: rule R4 on the cached span", f and f[0].rule == "R4" and f[0].span_name.startswith("chat "))

for case in ("gptcache_712_after", "upstash_2_after", "clean_dated_names"):
    t(f"{case}: no findings", run(case) == [])

f = run("litellm_caching_groups")
t("caching groups without allow-group: one warning", len(sev(f, "warning")) == 1)
f = run("litellm_caching_groups", groups=[("gpt-4o", "gpt-4o-mini")])
t("caching groups with allow-group: no warning", sev(f, "warning") == [])
t("caching groups with allow-group: one info", len(sev(f, "info")) == 1)

t("copied model: silent (known blind spot)", run("copied_model") == [])

# --- Evidence in each finding --------------------------------------------------
f = run("gptcache_712_before")[0]
t("finding names the requested model", f.requested == "claude-3-5-sonnet")
t("finding names the served model", f.served == "gpt-4o-mini-2024-07-18")
t("finding carries trace and span ids", len(f.trace_id) == 32 and len(f.span_id) == 16)
t("served model mapped back to the model that produces it", "gpt-4o-mini" in f.message)

# --- Edge cases from the plan ----------------------------------------------
def doc(attrs_list):
    spans = [{"traceId": "a" * 32, "spanId": f"{i:016x}", "name": "chat x",
              "attributes": [{"key": k, "value": v} for k, v in attrs]} for i, attrs in enumerate(attrs_list)]
    return {"resourceSpans": [{"scopeSpans": [{"spans": spans}]}]}

d = doc([[("gen_ai.response.cached", {"boolValue": True}), ("gen_ai.request.model", {"stringValue": "gpt-4o"})]])
f = traces.check_model(traces.spans_from(d))
t("cached span missing response model: one info", len(f) == 1 and f[0].severity == "info")

d = doc([[("gen_ai.request.model", {"stringValue": "a"}), ("gen_ai.response.model", {"stringValue": "b"})]])
t("uncached mismatch is not a cache finding", traces.check_model(traces.spans_from(d)) == [])

d = doc([[("gen_ai.response.cached", {"boolValue": False}), ("gen_ai.request.model", {"stringValue": "a"}),
          ("gen_ai.response.model", {"stringValue": "b"})]])
t("cached=false is not a cache hit", traces.check_model(traces.spans_from(d)) == [])

legacy = {"resourceSpans": [{"instrumentationLibrarySpans": doc([[("gen_ai.response.cached", {"boolValue": True}),
          ("gen_ai.request.model", {"stringValue": "a"}), ("gen_ai.response.model", {"stringValue": "b"})]])
          ["resourceSpans"][0]["scopeSpans"]}]}
t("older OTLP layout (instrumentationLibrarySpans) is read", len(traces.check_model(traces.spans_from(legacy))) == 1)

with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as tmp:
    for name in ("gptcache_712_after", "gptcache_712_before"):
        tmp.write(json.dumps(json.load(open(os.path.join(DIR, name + ".json")))) + "\n")
t("JSON Lines export with several documents is read", len(traces.check_model(traces.load(tmp.name))) == 1)
os.unlink(tmp.name)


# --- Real LiteLLM 1.115.1 trace (plan addendum) --------------------------------
f = run("litellm_real_caching_groups")
t("real LiteLLM trace: litellm.cache_hit counted, one warning", len(sev(f, "warning")) == 1 and len(f) == 1)
t("real LiteLLM trace: warning is the gpt-4o request served gpt-4o-mini",
  f and f[0].requested == "openai/gpt-4o" and f[0].served == "gpt-4o-mini")
f = run("litellm_real_caching_groups", groups=[("gpt-4o", "gpt-4o-mini")])
t("real LiteLLM trace with allow-group: no warning, one info", sev(f, "warning") == [] and len(sev(f, "info")) == 1)

d = doc([[("litellm.cache_hit", {"boolValue": True}), ("gen_ai.request.model", {"stringValue": "openai/gpt-4o-mini"}),
          ("gen_ai.response.model", {"stringValue": "gpt-4o-mini"})]])
t("provider prefix on the request name is not a mismatch", traces.check_model(traces.spans_from(d)) == [])
d = doc([[("vendor.hit", {"boolValue": True}), ("gen_ai.request.model", {"stringValue": "a"}),
          ("gen_ai.response.model", {"stringValue": "b"})]])
t("unknown vendor flag is not a hit by default", traces.check_model(traces.spans_from(d)) == [])
t("extra cache flag can be declared",
  len(traces.check_model(traces.spans_from(d), cache_flags=traces.CACHE_FLAGS + ("vendor.hit",))) == 1)

# --- Real OpenInference trace: no served model, no cache flag (documented blind spot) ----------
oi = traces.load(os.path.join(DIR, "openinference_real_caching_groups.json"))
t("OpenInference trace: 4 LLM spans read", len(oi) == 4)
t("OpenInference trace: no cache flag or served model recorded",
  not any(traces._is_hit(s.attributes, traces.CACHE_FLAGS) or traces.RESPONSE_MODEL in s.attributes for s in oi))
t("OpenInference trace: silent (blind spot, not a pass)", traces.check_model(oi) == [])

# --- Command line ----------------------------------------------------------
def cli(*args):
    p = subprocess.run([sys.executable, "-m", "keyed_values.traces", *args], cwd=ROOT,
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr

code, out = cli("check", os.path.join(DIR, "gptcache_712_before.json"))
t("CLI exits 1 on a warning", code == 1)
t("CLI prints the rule and both models", "R4" in out and "claude-3-5-sonnet" in out and "gpt-4o-mini" in out)
code, _ = cli("check", os.path.join(DIR, "gptcache_712_after.json"))
t("CLI exits 0 when clean", code == 0)
code, _ = cli("check", "--allow-group", "gpt-4o,gpt-4o-mini", os.path.join(DIR, "litellm_caching_groups.json"))
t("CLI exits 0 when the only hit is allowed sharing", code == 0)
code, out = cli("check", "--json", os.path.join(DIR, "upstash_2_before.json"))
t("CLI --json prints one object per finding", code == 1 and json.loads(out)[0]["rule"] == "R4")
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tmp:
    json.dump(d, tmp)
code, _ = cli("check", "--cache-flag", "vendor.hit", tmp.name)
t("CLI --cache-flag counts the declared attribute", code == 1)
os.unlink(tmp.name)
code, _ = cli("check", os.path.join(DIR, "does_not_exist.json"))
t("CLI exits 2 when a file cannot be read", code == 2)

for name, ok in R:
    print(("PASS " if ok else "FAIL ") + name)
print(f"{sum(ok for _, ok in R)}/{len(R)} passed")
sys.exit(0 if all(ok for _, ok in R) else 1)
