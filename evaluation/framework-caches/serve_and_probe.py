#!/usr/bin/env python3
"""Start an app command, wait for its port, run every probe, stop the app, save transcript and logs.
Usage: serve_and_probe.py --package NAME --version V --eco npm --cwd DIR --cmd "node app.js" --port 3111 --out results/probes"""
import argparse, csv, json, os, signal, socket, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe

def wait_port(port, secs=30):
    end = time.time() + secs
    while time.time() < end:
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.5).close(); return True
        except OSError: time.sleep(0.25)
    return False

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", required=True); ap.add_argument("--version", default="")
    ap.add_argument("--eco", default=""); ap.add_argument("--cwd", default=".")
    ap.add_argument("--cmd", required=True); ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    env = dict(os.environ, PORT=str(a.port))
    log = open(os.path.join(a.out, f"{a.package.replace('/', '_')}.applog.txt"), "w")
    p = subprocess.Popen(a.cmd, shell=True, cwd=a.cwd, env=env, stdout=log, stderr=subprocess.STDOUT,
                         preexec_fn=os.setsid)
    try:
        if not wait_port(a.port):
            res = [{"probe": n, "outcome": "error", "detail": "app did not start in 30 s",
                    "gzip_to_identity": False, "vary_header_seen": "", "transcript": []} for n in probe.PROBE_NAMES]
        else:
            res = probe.run_all("127.0.0.1", a.port)
    finally:
        try: os.killpg(os.getpgid(p.pid), signal.SIGTERM)
        except ProcessLookupError: pass
        log.close()
    safe = a.package.replace("/", "_")
    with open(os.path.join(a.out, f"{safe}.json"), "w") as f:
        json.dump({"package": a.package, "version": a.version, "eco": a.eco, "results": res}, f, indent=1)
    path = os.path.join(a.out, "outcomes.csv"); new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["package", "version", "eco", "probe", "outcome", "detail", "gzip_to_identity", "vary_header_seen"])
        for r in res: w.writerow([a.package, a.version, a.eco, r["probe"], r["outcome"], r["detail"],
                                  r["gzip_to_identity"], r["vary_header_seen"]])
    for r in res: print(a.package, r["probe"], r["outcome"])

if __name__ == "__main__":
    main()
