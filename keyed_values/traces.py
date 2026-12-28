"""Production check from traces: cache hits served from another model's entry (rule R4).

Reads exported OpenTelemetry traces (OTLP JSON, or JSON Lines of OTLP documents) and reports spans
marked as a full cache hit (``gen_ai.response.cached = true``, or LiteLLM's ``litellm.cache_hit``)
whose ``gen_ai.response.model`` differs from ``gen_ai.request.model``. A provider prefix on the
requested name (``openai/gpt-4o``) is ignored when matching.

Providers often answer under a dated name (a ``gpt-4o`` request comes back as
``gpt-4o-2024-08-06``), so a request/response pair seen on an *uncached* span in the same input is
treated as normal. Models that share answers on purpose (LiteLLM caching groups) are declared with
``allow_groups``; a hit inside one group is reported as ``info``.

Command line::

    python -m keyed_values.traces check traces.json [more.json ...]
        [--allow-group gpt-4o,gpt-4o-mini] [--cache-flag ATTRIBUTE] [--json]

Exit code 1 if any warning is found, 0 otherwise, 2 if a file cannot be read.

Limits: the check sees only what the instrumentation records. If it copies the requested model into
``gen_ai.response.model`` on a cached span, a cross-model hit is invisible (OpenTelemetry
semantic-conventions-genai PR #928 proposes forbidding that). Caller, tenant, system prompt and age
checks need data that caches do not export yet.
"""
import argparse
import json
import sys
from dataclasses import asdict, dataclass
from typing import Dict, Iterable, Iterator, List, Mapping, Optional, Sequence, Set, Tuple

CACHED = "gen_ai.response.cached"
# Vendor flags seen in real traces that mean the same thing (LiteLLM's built-in logging uses its own).
CACHE_FLAGS = (CACHED, "litellm.cache_hit")
REQUEST_MODEL = "gen_ai.request.model"
RESPONSE_MODEL = "gen_ai.response.model"

__all__ = ["Span", "Finding", "spans_from", "load", "check_model", "main"]


@dataclass(frozen=True)
class Span:
    trace_id: str
    span_id: str
    name: str
    attributes: Mapping[str, object]


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: str  # "warning" or "info"
    trace_id: str
    span_id: str
    span_name: str
    requested: Optional[str]
    served: Optional[str]
    message: str


def _value(v: object) -> object:
    """Decodes an OTLP JSON AnyValue."""
    if not isinstance(v, dict):
        return v
    if "stringValue" in v:
        return v["stringValue"]
    if "boolValue" in v:
        return v["boolValue"]
    if "intValue" in v:
        try:
            return int(v["intValue"])
        except (TypeError, ValueError):
            return v["intValue"]
    if "doubleValue" in v:
        return v["doubleValue"]
    if "arrayValue" in v:
        return [_value(x) for x in v["arrayValue"].get("values", [])]
    if "kvlistValue" in v:
        return {kv.get("key"): _value(kv.get("value")) for kv in v["kvlistValue"].get("values", [])}
    return None


def spans_from(document: Mapping[str, object]) -> List[Span]:
    """Spans in one OTLP JSON document (``scopeSpans`` or the older ``instrumentationLibrarySpans``)."""
    out: List[Span] = []
    for resource in document.get("resourceSpans", []) or []:
        scopes = resource.get("scopeSpans") or resource.get("instrumentationLibrarySpans") or []
        for scope in scopes:
            for s in scope.get("spans", []) or []:
                attrs = {a.get("key"): _value(a.get("value")) for a in s.get("attributes", []) or []}
                out.append(Span(str(s.get("traceId", "")), str(s.get("spanId", "")), str(s.get("name", "")), attrs))
    return out


def _documents(text: str) -> Iterator[Mapping[str, object]]:
    try:
        yield json.loads(text)
        return
    except json.JSONDecodeError:
        pass
    for line in text.splitlines():  # JSON Lines: one OTLP document per line
        if line.strip():
            yield json.loads(line)


def load(path: str) -> List[Span]:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    spans: List[Span] = []
    for document in _documents(text):
        spans.extend(spans_from(document))
    return spans


def _name(v: object) -> Optional[str]:
    return v if isinstance(v, str) and v else None


def _bare(name: str) -> str:
    """``openai/gpt-4o`` -> ``gpt-4o``: LiteLLM records the provider prefix on some spans only."""
    return name.split("/", 1)[1] if "/" in name else name


def _is_hit(attrs: Mapping[str, object], flags: Sequence[str]) -> bool:
    return any(attrs.get(f) is True for f in flags)


def check_model(spans: Iterable[Span], allow_groups: Sequence[Iterable[str]] = (),
                cache_flags: Sequence[str] = CACHE_FLAGS) -> List[Finding]:
    """Rule R4: a cache hit whose answer came from another model than the one requested.

    A span is a cache hit when any attribute in ``cache_flags`` is ``True``. A request name with a
    provider prefix (``openai/gpt-4o``) is matched as the model after the prefix.
    """
    spans = list(spans)
    normal: Set[Tuple[str, str]] = set()
    produced_by: Dict[str, Set[str]] = {}
    for s in spans:
        if _is_hit(s.attributes, cache_flags):
            continue
        req, resp = _name(s.attributes.get(REQUEST_MODEL)), _name(s.attributes.get(RESPONSE_MODEL))
        if req and resp:
            normal.add((_bare(req), resp))
            produced_by.setdefault(resp, set()).add(_bare(req))
    groups = [frozenset(g) for g in allow_groups]

    findings: List[Finding] = []
    for s in spans:
        if not _is_hit(s.attributes, cache_flags):
            continue
        req, resp = _name(s.attributes.get(REQUEST_MODEL)), _name(s.attributes.get(RESPONSE_MODEL))
        if not req or not resp:
            missing = " and ".join(n for n, v in ((REQUEST_MODEL, req), (RESPONSE_MODEL, resp)) if not v)
            findings.append(Finding("R4", "info", s.trace_id, s.span_id, s.name, req, resp,
                                    f"cache hit cannot be checked: {missing} not recorded"))
            continue
        if req == resp or _bare(req) == resp or _bare(req) == _bare(resp) or (_bare(req), resp) in normal:
            continue
        sources = produced_by.get(resp, set()) | {resp}
        source_text = ", ".join(sorted(sources - {resp}))
        origin = f"{resp} (seen answering uncached {source_text} calls)" if source_text else resp
        if any((req in g or _bare(req) in g) and sources & g for g in groups):
            findings.append(Finding("R4", "info", s.trace_id, s.span_id, s.name, req, resp,
                                    f"cache hit for {req} served from {origin}: declared shared group"))
        else:
            findings.append(Finding("R4", "warning", s.trace_id, s.span_id, s.name, req, resp,
                                    f"cache hit for {req} served an answer from {origin}"))
    return findings


def _parse_groups(values: Sequence[str]) -> List[Tuple[str, ...]]:
    return [tuple(m.strip() for m in v.split(",") if m.strip()) for v in values]


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m keyed_values.traces",
                                     description="Check exported OpenTelemetry traces for cache hits served from another model.")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="check OTLP JSON trace files")
    check.add_argument("files", nargs="+")
    check.add_argument("--allow-group", action="append", default=[], metavar="MODEL,MODEL",
                       help="models that share cached answers on purpose (repeatable)")
    check.add_argument("--cache-flag", action="append", default=[], metavar="ATTRIBUTE",
                       help="another boolean span attribute that marks a cache hit (repeatable)")
    check.add_argument("--json", action="store_true", help="print findings as JSON")
    args = parser.parse_args(argv)

    spans: List[Span] = []
    for path in args.files:
        try:
            spans.extend(load(path))
        except (OSError, ValueError) as e:
            print(f"error: cannot read {path}: {e}", file=sys.stderr)
            return 2
    flags = tuple(CACHE_FLAGS) + tuple(args.cache_flag)
    findings = check_model(spans, allow_groups=_parse_groups(args.allow_group), cache_flags=flags)
    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=1))
    else:
        for f in findings:
            print(f"{f.severity.upper():7} {f.rule} trace={f.trace_id} span={f.span_id} {f.message}")
        warnings = sum(f.severity == "warning" for f in findings)
        print(f"{len(spans)} spans, {sum(_is_hit(s.attributes, flags) for s in spans)} cache hits, "
              f"{warnings} warnings, {len(findings) - warnings} info")
    return 1 if any(f.severity == "warning" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
