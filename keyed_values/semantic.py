"""Keyed Values semantic-cache mode: a stored answer must not be served under another context.

Semantic caches match questions by similarity, so the exact-key checks in core.py do not apply.
This module checks them with a counterfactual probe at the cache boundary: after an answer is
stored for a question under some context, the *identical* question is looked up again with one
context field changed. Because the question text is identical, a hit cannot be explained by
similarity: it means the cache ignored (or blurred) that field. Plan, addendum and results:
evaluation/semantic-mode/.

Two entry points:

``checked(cache)``  wraps a cache with LangChain's interface (``lookup(prompt, llm_string)``,
                    ``update(prompt, llm_string, return_val)``). After each update it probes
                    ``llm_string`` (model name and generation settings, as one field).
``probe(get, data, fields)``  generic: ``get(data)`` returns a cached answer or None; each named
                    field of the request ``data`` is changed in turn and looked up again.

Findings are ``SemanticScopeError`` (a ``Violation``) and follow ``configure(mode=...)``: strict
raises, warn and deferred record them in ``violations()``, off makes no probe lookups at all.
Only fields the interface exposes are probed; tenant or user scope is not checked in this release.
The probe costs one extra lookup per field per stored answer, in test modes only.
"""
from __future__ import annotations

from typing import Any, Callable, Iterable, List, Mapping, Optional

from .core import Violation, _config, _report

__all__ = ["SemanticScopeError", "checked", "probe", "unwrap", "PROBE_MARK"]

PROBE_MARK = " [keyed-values probe]"


class SemanticScopeError(Violation):
    """A cache served an answer stored under one context to a request with another."""

    kind = "semantic-scope"

    def __init__(self, cache: str, field: str, prompt: Any, original: Any, changed: Any):
        self.cache = cache
        self.field = field
        self.prompt = prompt
        self.original = original
        self.changed = changed
        super().__init__(
            f"semantic scope ({cache}): an answer stored for {prompt!r} was returned when only "
            f"{field} changed ({original!r} -> {changed!r}). The cache does not separate on {field}; "
            f"scope lookups by it (an exact filter or a separate cache), not only through similarity."
        )


def _active() -> bool:
    return _config["mode"] != "off"


def _changed_value(value: Any) -> Any:
    """A different, still plausible value of the same kind."""
    if value is None:
        return PROBE_MARK.strip()
    if isinstance(value, bool):
        return not value
    if isinstance(value, (int, float)):
        return value + 1
    if isinstance(value, str):
        return value + PROBE_MARK
    raise TypeError(f"cannot build a probe value for {type(value).__name__}; probe str, number, bool or None fields")


def probe(get: Callable[[Mapping[str, Any]], Any], data: Mapping[str, Any], fields: Iterable[str],
          *, cache: str = "cache", prompt: Any = None) -> List[SemanticScopeError]:
    """Look ``data`` up again with each field in ``fields`` changed; report every hit.

    Call it right after the answer for ``data`` was stored. ``get`` must not store anything.
    Returns the findings (in warn or deferred mode); in strict mode the first one is raised."""
    if not _active():
        return []
    found: List[SemanticScopeError] = []
    shown = prompt if prompt is not None else dict(data)
    for field in fields:
        original = data.get(field)
        changed = dict(data)
        changed[field] = _changed_value(original)
        if get(changed) is not None:
            err = SemanticScopeError(cache, field, shown, original, changed[field])
            found.append(err)
            _report(err)
    return found


try:  # LangChain is optional: subclass its BaseCache when present so set_llm_cache accepts the wrapper
    from langchain_core.caches import BaseCache as _Base
except Exception:  # pragma: no cover - langchain not installed
    _Base = object


class _Checked(_Base):
    """Pass-through wrapper that probes ``llm_string`` after each update."""

    def __init__(self, cache: Any, name: Optional[str] = None):
        object.__setattr__(self, "_kv_inner", cache)
        object.__setattr__(self, "_kv_name", name or type(cache).__name__)

    # reads and writes go straight to the wrapped cache
    def lookup(self, prompt: str, llm_string: str) -> Any:
        return self._kv_inner.lookup(prompt, llm_string)

    def update(self, prompt: str, llm_string: str, return_val: Any) -> None:
        self._kv_inner.update(prompt, llm_string, return_val)
        if _active():
            self._probe(prompt, llm_string, self._kv_inner.lookup(prompt, _changed_value(llm_string)))

    async def alookup(self, prompt: str, llm_string: str) -> Any:
        return await self._kv_inner.alookup(prompt, llm_string)

    async def aupdate(self, prompt: str, llm_string: str, return_val: Any) -> None:
        await self._kv_inner.aupdate(prompt, llm_string, return_val)
        if _active():
            self._probe(prompt, llm_string, await self._kv_inner.alookup(prompt, _changed_value(llm_string)))

    def _probe(self, prompt: str, llm_string: str, hit: Any) -> None:
        if _active() and hit is not None:
            _report(SemanticScopeError(self._kv_name, "llm_string", prompt, llm_string, _changed_value(llm_string)))

    def clear(self, **kwargs: Any) -> None:
        return self._kv_inner.clear(**kwargs)

    async def aclear(self, **kwargs: Any) -> None:
        return await self._kv_inner.aclear(**kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._kv_inner, name)

    def __repr__(self) -> str:
        return f"checked({self._kv_inner!r})"


def checked(cache: Any, name: Optional[str] = None) -> Any:
    """Wrap a LangChain-interface cache so each update is followed by an ``llm_string`` probe."""
    return _Checked(cache, name)


def unwrap(cache: Any) -> Any:
    """The cache inside a ``checked`` wrapper (or the argument itself)."""
    return getattr(cache, "_kv_inner", cache) if isinstance(cache, _Checked) else cache
