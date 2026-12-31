import asyncio, sys
sys.path.insert(0, "/tmp/v82/clones/manojmallick__gavio/packages/gavio-py")
from gavio.request import GavioRequest
from gavio.response import GavioResponse
from gavio.context import InterceptorContext
from gavio.interceptors.cache.interceptor import SemanticCache
from gavio.interceptors.cache.embedding import HashingEmbedder
import gavio.request as rq
Provider = rq.Provider
prov = list(Provider)
pA, pB = prov[0], prov[1]
cache = SemanticCache(embedder=HashingEmbedder(), similarity_threshold=0.95)
calls = []
def mk(label):
    async def call_next(req):
        calls.append(label)
        return GavioResponse(trace_id=req.trace_id, content=label, model=req.model, provider=req.provider.value)
    return call_next
async def go():
    msgs = [{"role": "user", "content": "Summarise the refund policy in one line"}]
    A = GavioRequest(messages=msgs, model="model-X", provider=pA, options={"temperature": 0})
    B = GavioRequest(messages=msgs, model="model-Y", provider=pB, options={"temperature": 1.0})
    # exact keys differ (model, provider, options), so only the semantic tier can serve B
    print("exact keys differ:", cache._exact_key(A) != cache._exact_key(B))
    rA = await cache.around(A, InterceptorContext(trace_id=A.trace_id), mk("REPLY-FROM-MODEL-X"))
    rB = await cache.around(B, InterceptorContext(trace_id=B.trace_id), mk("REPLY-FROM-MODEL-Y"))
    print("provider calls:", calls, "| B got:", rB.content, rB.cache_type)
asyncio.run(go())
