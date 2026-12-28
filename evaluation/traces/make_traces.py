"""Writes the synthetic test traces in tests/traces/ (deterministic). Run: python3 evaluation/traces/make_traces.py"""
import hashlib
import json
import os

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "tests", "traces")


def _hex(seed, n):
    return hashlib.sha256(seed.encode()).hexdigest()[:n]


def span(case, i, req, resp, cached):
    attrs = [{"key": "gen_ai.operation.name", "value": {"stringValue": "chat"}}]
    if req is not None:
        attrs.append({"key": "gen_ai.request.model", "value": {"stringValue": req}})
    if resp is not None:
        attrs.append({"key": "gen_ai.response.model", "value": {"stringValue": resp}})
    if cached:
        attrs.append({"key": "gen_ai.response.cached", "value": {"boolValue": True}})
    return {"traceId": _hex(f"{case}-t{i}", 32), "spanId": _hex(f"{case}-s{i}", 16),
            "name": f"chat {req}", "kind": 3, "attributes": attrs}


def doc(case, spans, service):
    return {"resourceSpans": [{
        "resource": {"attributes": [{"key": "service.name", "value": {"stringValue": service}}]},
        "scopeSpans": [{"scope": {"name": "synthetic"}, "spans": [span(case, i, *s) for i, s in enumerate(spans)]}]}]}


MINI, FOUR, SONNET, TURBO = "gpt-4o-mini-2024-07-18", "gpt-4o-2024-08-06", "claude-3-5-sonnet-20241022", "gpt-3.5-turbo-0125"
CASES = {
    "gptcache_712_before": ("gptcache-app", [("gpt-4o-mini", MINI, False), ("claude-3-5-sonnet", MINI, True)]),
    "gptcache_712_after": ("gptcache-app", [("gpt-4o-mini", MINI, False), ("claude-3-5-sonnet", SONNET, False)]),
    "upstash_2_before": ("langchain-app", [("gpt-3.5-turbo", TURBO, False), ("gpt-4o", TURBO, True)]),
    "upstash_2_after": ("langchain-app", [("gpt-3.5-turbo", TURBO, False), ("gpt-4o", FOUR, False)]),
    "higress_5589_before": ("higress-gateway", [("gpt-4o-mini", MINI, False), ("gpt-4o", "from-cache", True)]),
    "litellm_caching_groups": ("litellm-router", [("gpt-4o-mini", MINI, False), ("gpt-4o", MINI, True)]),
    "clean_dated_names": ("litellm-proxy", [("gpt-4o", FOUR, False), ("gpt-4o", FOUR, True), ("gpt-4o-mini", MINI, False), ("gpt-4o-mini", MINI, True)]),
    "copied_model": ("copying-instrumentation", [("gpt-4o-mini", MINI, False), ("gpt-4o", "gpt-4o", True)]),
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, (service, spans) in CASES.items():
        with open(os.path.join(OUT, name + ".json"), "w") as f:
            json.dump(doc(name, spans, service), f, indent=1)
            f.write("\n")
    print(f"wrote {len(CASES)} trace files to tests/traces/")
