"""Stage 0b: npm registry keyword searches. Saves raw JSON pages and writes candidate rows.
usage: python3 s0_npm.py raw_dir out.csv [--registry URL]"""
import argparse, csv, json, os, urllib.parse, urllib.request
from s0_extract import URL_RE, norm_repo

QUERIES = ["keywords:semantic-cache", "keywords:llm-cache", "keywords:llm-gateway", "keywords:ai-gateway"]
REGISTRY = "https://registry.npmjs.org/-/v1/search"


def rows_from_page(page, query):
    rows = []
    for obj in page.get("objects", []):
        link = ((obj.get("package") or {}).get("links") or {}).get("repository") or ""
        m = URL_RE.search(link)
        r = norm_repo(m.group(1), m.group(2)) if m else None
        if r:
            rows.append((r[0], r[1], "npm:%s" % query))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("raw")
    ap.add_argument("out")
    ap.add_argument("--registry", default=REGISTRY)
    ap.add_argument("--size", type=int, default=250)
    a = ap.parse_args(argv)
    os.makedirs(a.raw, exist_ok=True)
    rows = []
    for q in QUERIES:
        start, total, n = 0, None, 0
        while total is None or start < total:
            url = "%s?text=%s&size=%d&from=%d" % (a.registry, urllib.parse.quote(q), a.size, start)
            data = urllib.request.urlopen(url, timeout=60).read()
            open(os.path.join(a.raw, "%s_%d.json" % (q.replace(":", "_"), start)), "wb").write(data)
            page = json.loads(data)
            total = page.get("total", 0)
            got = len(page.get("objects", []))
            rows += rows_from_page(page, q)
            n += got
            if got == 0:
                break
            start += got
        print(q, "total", total, "read", n)
    with open(a.out, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["owner", "repo", "source"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
