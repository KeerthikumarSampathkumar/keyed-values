"""In-memory stand-in for upstash_vector.Index (evaluation/semantic-mode/PLAN_ADDENDUM1.md, item 2).

Supports only the calls the Upstash semantic-cache client makes: upsert, query (top_k,
include_metadata, namespace, filter), delete and reset. Identical text scores 1.0; other text
scores by word overlap (Jaccard), which is enough because the probe always reuses the identical
question. Filters: "field = 'value'" and "HAS NOT FIELD field" (the two forms the fix uses)."""
import re
from types import SimpleNamespace


class FakeIndex:
    def __init__(self, url=None, token=None, **_):
        self.spaces = {}

    def _space(self, namespace):
        return self.spaces.setdefault(namespace or "", {})

    def upsert(self, vectors, namespace=""):
        space = self._space(namespace)
        for vid, data, metadata in vectors:
            space[vid] = (data, dict(metadata or {}))

    @staticmethod
    def _score(a, b):
        if a == b:
            return 1.0
        wa, wb = set(str(a).lower().split()), set(str(b).lower().split())
        return len(wa & wb) / len(wa | wb) if wa | wb else 0.0

    @staticmethod
    def _passes(metadata, flt):
        if not flt:
            return True
        m = re.fullmatch(r"\s*HAS NOT FIELD (\w+)\s*", flt)
        if m:
            return m.group(1) not in metadata
        m = re.fullmatch(r"\s*(\w+) = '([^']*)'\s*", flt)
        if m:
            return metadata.get(m.group(1)) == m.group(2)
        raise ValueError("filter not supported by the stand-in: " + flt)

    def query(self, data=None, top_k=1, include_metadata=False, namespace="", filter=None, **_):
        rows = [SimpleNamespace(id=vid, score=self._score(data, d), metadata=md if include_metadata else None)
                for vid, (d, md) in self._space(namespace).items() if self._passes(md, filter)]
        rows.sort(key=lambda r: -r.score)
        return rows[:top_k]

    def delete(self, ids, namespace=""):
        space = self._space(namespace)
        for vid in ids:
            space.pop(vid, None)

    def reset(self, namespace=""):
        self._space(namespace).clear()
