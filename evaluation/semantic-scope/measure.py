"""Measurement for PLAN.md: cross-model hits in GPTCache's semantic mode.
Needs: pip install gptcache==0.1.44 faiss-cpu onnxruntime huggingface_hub transformers numpy sqlalchemy
and network access to huggingface.co for the default embedding model.
Run: python measure.py            (real embedding; writes results.json)
     python measure.py --dry-run  (stand-in hashing embedding; checks plumbing only, not reported)"""
import argparse, atexit, hashlib, json, os, shutil, sys, tempfile, time
from typing import Any, Dict

import numpy as np
from gptcache import Cache, Config
from gptcache.adapter.api import get, put
from gptcache.manager import CacheBase, VectorBase, get_data_manager
from gptcache.processor.pre import last_content
from gptcache.similarity_evaluation.distance import SearchDistanceEvaluation

HERE = os.path.dirname(os.path.abspath(__file__))
# One scratch folder, removed at exit. Registered before any cache exists, so it runs after
# GPTCache's own exit-time index flush (exit handlers run in reverse order).
SCRATCH = tempfile.mkdtemp(prefix="gptcache-scope-")
atexit.register(shutil.rmtree, SCRATCH, True)


def last_content_with_model(data: Dict[str, Any], **_: Dict[str, Any]) -> str:
    """Verbatim from GPTCache PR #719, commit 88363cc (gptcache/processor/pre.py)."""
    messages = data.get("messages") or []
    system_contents = [
        message.get("content")
        for message in messages
        if isinstance(message, dict) and message.get("role") == "system"
    ]
    return json.dumps(
        {
            "model": data.get("model"),
            "system": system_contents,
            "content": messages[-1]["content"] if messages else None,
        },
        ensure_ascii=False,
        sort_keys=True,
        default=str,
    )


KEY_FUNCS = {"last_content": last_content, "last_content_with_model": last_content_with_model}
PAIRS = [("gpt-4o", "claude-3-5-sonnet"), ("gpt-4o", "gpt-4o-mini")]
THRESHOLDS = [0.8, 0.95]


class HashEmbedding:  # dry run only: deterministic bag-of-words hashing, NOT a real model
    dimension = 256

    def to_embeddings(self, text: str, **_: Any) -> np.ndarray:
        v = np.zeros(self.dimension, dtype="float32")
        for w in str(text).lower().split():
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % self.dimension] += 1
        n = np.linalg.norm(v)
        return v / n if n else v


def request(model: str, question: str) -> str:
    return json.dumps({"model": model, "messages": [{"role": "user", "content": question}]})


def run_one(embedding: Any, key_name: str, model_a: str, model_b: str, threshold: float, data: list) -> Dict[str, Any]:
    key_func = KEY_FUNCS[key_name]
    workdir = tempfile.mkdtemp(dir=SCRATCH)
    if True:
        cache = Cache()
        cache.init(
            pre_embedding_func=lambda d, **kw: key_func(json.loads(d["prompt"]), **kw),
            embedding_func=embedding.to_embeddings,
            data_manager=get_data_manager(
                CacheBase("sqlite", sql_url=f"sqlite:///{workdir}/c.db"),
                VectorBase("faiss", dimension=embedding.dimension, index_path=f"{workdir}/f.index"),
                max_size=100000),
            similarity_evaluation=SearchDistanceEvaluation(),
            config=Config(similarity_threshold=threshold),
        )
        for i, pair in enumerate(data):
            put(request(model_a, pair["origin"]), f"answer-{i}", cache_obj=cache)
        cross = sum(get(request(model_b, p["origin"]), cache_obj=cache) is not None for p in data)
        calib_hits = calib_correct = 0
        for i, p in enumerate(data):
            got = get(request(model_a, p["similar"]), cache_obj=cache)
            calib_hits += got is not None
            calib_correct += got == f"answer-{i}"
        return {"key": key_name, "model_a": model_a, "model_b": model_b, "threshold": threshold,
                "n": len(data), "cross_model_hits": cross, "calibration_hits": calib_hits,
                "calibration_correct": calib_correct}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="dry run only: use the first N pairs")
    args = ap.parse_args()
    data = json.load(open(os.path.join(HERE, "gptcache_mock_data.json")))
    if args.dry_run:
        embedding, label = HashEmbedding(), "dry-run hashing embedding (not reported)"
        if args.limit:
            data = data[: args.limit]
    else:
        from gptcache.embedding import Onnx
        embedding, label = Onnx(), "Onnx() default, GPTCache/paraphrase-albert-onnx"
    results = []
    for key in KEY_FUNCS:
        for a, b in PAIRS:
            for t in THRESHOLDS:
                r = run_one(embedding, key, a, b, t, data)
                print(f"{key:24} {a} vs {b:18} t={t}: cross-model {r['cross_model_hits']}/{r['n']}, "
                      f"calibration {r['calibration_hits']}/{r['n']} (correct {r['calibration_correct']})", flush=True)
                results.append(r)
    out = "results_dry_run.json" if args.dry_run else "results.json"
    import gptcache
    json.dump({"embedding": label, "gptcache_version": gptcache.__version__,
               "run_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "results": results},
              open(os.path.join(HERE, out), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
