"""Stage 0a: pull GitHub repository links out of the named sections of pinned lists.
usage: python3 s0_extract.py lists_config.json lists_dir out.csv
Errors (does not guess) if a list is not at its pinned commit or a named section is missing."""
import csv, json, os, re, subprocess, sys

URL_RE = re.compile(r"https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)")
SKIP_OWNERS = {"orgs", "sponsors", "topics", "features", "marketplace", "settings", "login", "apps", "about", "pricing",
               "collections", "trending", "explore", "search", "notifications", "issues", "pulls", "security",
               "enterprise", "readme", "site", "customer-stories", "solutions", "resources", "contact", "join", "new"}
HEAD_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")


def norm_heading(text):
    text = re.split(r"\s+[\u2014\u2013-]\s+", text.strip(), 1)[0]
    text = re.sub(r"^[^\w(]+", "", text)
    return re.sub(r"\s+", " ", text).strip().lower()


def headings(lines):
    out, fence = [], False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        m = None if fence else HEAD_RE.match(line)
        if m:
            out.append((i, len(m.group(1)), norm_heading(m.group(2))))
    return out


def section_texts(lines, wanted):
    hs = headings(lines)
    found = []
    for k, (i, lvl, name) in enumerate(hs):
        if name == wanted.lower():
            end = len(lines)
            for (j, lvl2, _) in hs[k + 1:]:
                if lvl2 <= lvl:
                    end = j
                    break
            found.append("\n".join(lines[i:end]))
    return found


def norm_repo(owner, repo):
    repo = repo.rstrip(".")
    repo = re.sub(r"\.git$", "", repo).rstrip(".")
    if not owner or not repo or owner.lower() in SKIP_OWNERS:
        return None
    return owner, repo


def urls_in(text):
    seen = []
    for m in URL_RE.finditer(text):
        r = norm_repo(m.group(1), m.group(2))
        if r:
            seen.append(r)
    return seen


def main(argv=None):
    argv = argv or sys.argv[1:]
    cfg = json.load(open(argv[0], encoding="utf8"))
    base, out = argv[1], argv[2]
    rows = []
    for L in cfg:
        d = os.path.join(base, L["dir"])
        head = subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        if head != L["commit"]:
            sys.exit("ERROR %s is at %s, pinned %s" % (L["id"], head or "no repo", L["commit"]))
        lines = open(os.path.join(d, L["readme"]), encoding="utf8").read().split("\n")
        for sec in L["sections"]:
            texts = section_texts(lines, sec)
            if not texts:
                sys.exit("ERROR %s: section not found: %s" % (L["id"], sec))
            for t in texts:
                for owner, repo in urls_in(t):
                    rows.append((owner, repo, "%s:%s" % (L["id"], sec)))
    with open(out, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["owner", "repo", "source"])
        w.writerows(rows)
    print("rows", len(rows))


if __name__ == "__main__":
    main()
