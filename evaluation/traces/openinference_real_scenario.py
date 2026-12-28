# Needs: pip install litellm openinference-instrumentation-litellm opentelemetry-sdk opentelemetry-exporter-otlp-proto-common  (tried with litellm 1.115.1, openinference-instrumentation-litellm 0.1.65)
"""Same caching-groups scenario, recorded by OpenInference's LiteLLM instrumentation instead of LiteLLM's own."""
import base64, json, time
from google.protobuf.json_format import MessageToDict
from opentelemetry.exporter.otlp.proto.common.trace_encoder import encode_spans
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from openinference.instrumentation.litellm import LiteLLMInstrumentor
import litellm
from litellm import Router
from litellm.caching.caching import Cache

exp = InMemorySpanExporter(); tp = TracerProvider(); tp.add_span_processor(SimpleSpanProcessor(exp))
LiteLLMInstrumentor().instrument(tracer_provider=tp)
litellm.cache = Cache(type="local")
dep = lambda n: {"model_name": n, "litellm_params": {"model": f"openai/{n}", "api_key": "sk-fake", "mock_response": f"answer from {n}"}}
router = Router(model_list=[dep("gpt-4o-mini"), dep("gpt-4o")], caching_groups=[("gpt-4o-mini", "gpt-4o")])
for model, q in [("gpt-4o-mini", "What is the refund policy?"), ("gpt-4o", "What is the refund policy?"),
                 ("gpt-4o", "How long does shipping take?"), ("gpt-4o-mini", "What is the refund policy?")]:
    r = router.completion(model=model, messages=[{"role": "user", "content": q}], caching=True)
    print(f"{model:12} cache_hit={(r._hidden_params or {}).get('cache_hit')!s:5} response.model={r.model}")
time.sleep(1); tp.force_flush()
d = MessageToDict(encode_spans(exp.get_finished_spans()))
for rs in d.get("resourceSpans", []):
    for ss in rs.get("scopeSpans", []):
        for s in ss.get("spans", []):
            for k in ("traceId", "spanId", "parentSpanId"):
                if k in s: s[k] = base64.b64decode(s[k]).hex()
json.dump(d, open("openinference_traces.json", "w"), indent=1)
print("spans:", len(exp.get_finished_spans()))
