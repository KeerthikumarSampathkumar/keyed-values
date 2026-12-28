# Needs: pip install litellm opentelemetry-sdk opentelemetry-exporter-otlp-proto-common  (tried with litellm 1.115.1)
"""Real LiteLLM run: Router with caching groups, mock responses (no API key), built-in OTel logging.
Writes the real spans as OTLP JSON (official protobuf encoder) to litellm_traces.json."""
import json, sys, time
from google.protobuf.json_format import MessageToDict
from opentelemetry.exporter.otlp.proto.common.trace_encoder import encode_spans
from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult

import litellm
from litellm import Router
from litellm.caching.caching import Cache
from litellm.integrations.opentelemetry import OpenTelemetry, OpenTelemetryConfig

class Collect(SpanExporter):
    def __init__(self): self.spans = []
    def export(self, spans): self.spans.extend(spans); return SpanExportResult.SUCCESS
    def shutdown(self): pass
    def force_flush(self, timeout_millis=30000): return True

def to_otlp_json(spans):
    d = MessageToDict(encode_spans(spans))
    for rs in d.get("resourceSpans", []):
        for ss in rs.get("scopeSpans", []):
            for s in ss.get("spans", []):
                for k in ("traceId", "spanId", "parentSpanId"):
                    if k in s:  # protobuf JSON gives base64; OTLP JSON uses hex
                        import base64; s[k] = base64.b64decode(s[k]).hex()
    return d

exp = Collect()
otel = OpenTelemetry(config=OpenTelemetryConfig(exporter=exp))
litellm.callbacks = [otel]
litellm.cache = Cache(type="local")

def dep(name, dated):
    return {"model_name": name, "litellm_params": {"model": f"openai/{name}", "api_key": "sk-fake",
            "mock_response": f"answer from {dated}"}}
router = Router(model_list=[dep("gpt-4o-mini", "gpt-4o-mini"), dep("gpt-4o", "gpt-4o")],
                caching_groups=[("gpt-4o-mini", "gpt-4o")])

calls = [("gpt-4o-mini", "What is the refund policy?"),   # miss
         ("gpt-4o", "What is the refund policy?"),        # hit via caching group (cross-model)
         ("gpt-4o", "How long does shipping take?"),      # miss: gpt-4o baseline
         ("gpt-4o-mini", "What is the refund policy?")]   # hit, same model
for model, q in calls:
    r = router.completion(model=model, messages=[{"role": "user", "content": q}], caching=True)
    hit = (getattr(r, "_hidden_params", {}) or {}).get("cache_hit")
    print(f"{model:12} cache_hit={hit!s:5} response.model={r.model} content={r.choices[0].message.content!r}")
time.sleep(3)
for p in [getattr(otel, "tracer_provider", None)]:
    try: p.force_flush()
    except Exception: pass
from opentelemetry import trace
try: trace.get_tracer_provider().force_flush()
except Exception: pass
time.sleep(1)
print(f"spans collected: {len(exp.spans)}")
json.dump(to_otlp_json(exp.spans), open("litellm_traces.json", "w"), indent=1)
