"""Version parsing and range tests for npm (semver) and PyPI (PEP 440). Returns None when a version cannot be parsed."""
import re

try:
    from packaging.version import InvalidVersion, Version
except Exception:  # pragma: no cover
    Version = None

SEMVER = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$")


def _pre_key(pre):
    if pre is None:
        return (1,)           # a release is above any pre-release of the same version
    parts = []
    for p in pre.split("."):
        parts.append((0, int(p), "") if p.isdigit() else (1, 0, p))
    return (0, tuple(parts))


def parse(eco, v):
    v = str(v).strip()
    if eco == "npm":
        m = SEMVER.match(v)
        if not m:
            return None
        return ((int(m.group(1)), int(m.group(2)), int(m.group(3))), _pre_key(m.group(4)))
    if eco == "PyPI":
        try:
            return Version(v)
        except Exception:
            return None
    return None


def in_events(eco, events, v):
    """OSV events, in order: introduced / fixed / last_affected / limit. True if version v is inside the range, None if unparseable."""
    pv = parse(eco, v)
    if pv is None:
        return None
    inside = False
    for ev in events:
        if "introduced" in ev:
            if ev["introduced"] == "0":
                inside = True
            else:
                s = parse(eco, ev["introduced"])
                if s is None:
                    return None
                if pv >= s:
                    inside = True
        elif "fixed" in ev:
            f = parse(eco, ev["fixed"])
            if f is None:
                return None
            if pv >= f:
                inside = False
        elif "last_affected" in ev:
            la = parse(eco, ev["last_affected"])
            if la is None:
                return None
            if pv > la:
                inside = False
    return inside
