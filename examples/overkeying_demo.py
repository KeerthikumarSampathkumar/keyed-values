"""Over-keying demo: find cache-key inputs that never change the result.

Keyed Values' original job is to catch keys that LEAVE OUT an input that matters
(a leak or wrong answer). This demo shows the mirror image: a key that INCLUDES
inputs that never change the result. Those inputs fragment the cache and lower the
hit rate, so dropping them saves money without changing any answer.

Run: python examples/overkeying_demo.py
"""
import keyed_values as kv

kv.configure(mode="warn", overkeying=True)

# A pretend LLM answer cache. The answer depends ONLY on the model and the prompt.
# The request also carries a request_id (unique per call), a timestamp, and a
# trace_id that the gateway adds for logging. None of those change the answer.
FAKE_ANSWERS = {
    ("gpt-4o-mini", "What is the refund policy?"): "You can return items within 30 days.",
    ("gpt-4o-mini", "What are your hours?"): "We are open 9am to 5pm.",
}


def llm_answer(req):
    # the real answer is a function of model + prompt only
    return FAKE_ANSWERS[(req["model"], req["prompt"])]


# The key includes everything on the request - including the three inputs that
# never affect the answer. This is the common, costly mistake.
@kv.cached(key=lambda req: (req["model"], req["prompt"],
                            req["request_id"], req["timestamp"], req["trace_id"]))
def cached_answer(req):
    return llm_answer(req)


# Two real users ask the SAME question. Because request_id / timestamp / trace_id
# differ, the over-keyed cache stores two separate entries and never gets a hit.
cached_answer({"model": "gpt-4o-mini", "prompt": "What is the refund policy?",
               "request_id": "req-1", "timestamp": 1000, "trace_id": "t-aaa"})
cached_answer({"model": "gpt-4o-mini", "prompt": "What is the refund policy?",
               "request_id": "req-2", "timestamp": 2000, "trace_id": "t-bbb"})

print("=== Over-keying findings (cost: these inputs fragment the cache) ===")
for f in kv.over_keys():
    print(" -", f.path, "never changed the result")
print()
for f in kv.over_keys():
    print(f)
print()
print("Leaks found (correctness):", len(kv.violations()))
print()
print("Takeaway: model and prompt stay in the key; dropping request_id, timestamp and")
print("trace_id would let the two identical questions share one cache entry - a hit")
print("instead of a second model call.")
