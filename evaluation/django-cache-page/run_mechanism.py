"""Part M driver of PLAN.md: one virtual environment per Django version tested, run mechanism.py in each, write the table.
usage: python3 run_mechanism.py OUT_DIR     (needs 'uv' and network access to PyPI)
Versions: latest 4.2.x, latest 5.2.x, latest stable; each with the latest Django REST framework that installs."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SPECS = [("4.2", "django>=4.2,<4.3"), ("5.2", "django>=5.2,<5.3"), ("latest", "django")]


def run_version(label, spec, out):
    venv = os.path.join(out, "venv_" + label)
    subprocess.run(["uv", "venv", "-q", "--python", sys.executable, venv], check=True)
    py = os.path.join(venv, "bin", "python")
    subprocess.run(["uv", "pip", "install", "-q", "-p", py, spec, "djangorestframework"], check=True)
    ver = subprocess.run([py, "-c", "import django,rest_framework as r;print(django.get_version(),r.VERSION)"],
                         capture_output=True, text=True, check=True).stdout.strip()
    p = subprocess.run([py, os.path.join(HERE, "mechanism.py"), "--all"], capture_output=True, text=True, check=True)
    return ver, json.loads(p.stdout)


def table(results):
    reads = []
    for v in results.values():
        for r in v["rows"]:
            if r["read"] not in reads:
                reads.append(r["read"])
    labels = list(results)
    head = "| read | " + " | ".join("%s (%s) plain | declared" % (l, results[l]["version"]) for l in labels) + " |\n"
    head += "|---|" + "---|---|" * len(labels) + "\n"
    body = ""
    for rd in reads:
        cells = []
        for l in labels:
            d = {(r["read"], r["variant"]): r["outcome"] for r in results[l]["rows"]}
            cells += [d.get((rd, "plain"), "?"), d.get((rd, "declared"), "?")]
        body += "| %s | %s |\n" % (rd, " | ".join(cells))
    return head + body


def main(out):
    os.makedirs(out, exist_ok=True)
    results = {}
    for label, spec in SPECS:
        ver, rows = run_version(label, spec, out)
        results[label] = dict(version=ver, rows=rows)
        print(label, ver, "done")
    json.dump(results, open(os.path.join(out, "mechanism_results.json"), "w"), indent=1)
    open(os.path.join(out, "mechanism_table.md"), "w").write(table(results))
    print(table(results))


if __name__ == "__main__":
    main(sys.argv[1])
