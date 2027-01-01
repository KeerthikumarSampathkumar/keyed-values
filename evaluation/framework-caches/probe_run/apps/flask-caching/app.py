import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from echo_py import build
from flask import Flask, request, make_response
from flask_caching import Cache
app = Flask(__name__)
cache = Cache(app, config={"CACHE_TYPE": "SimpleCache"})
def respond(vary=False):
    n, obj = build(request.method, request.path, request.query_string.decode(), request.headers, request.get_data(as_text=True))
    r = make_response(json.dumps(obj), 200); r.headers["Content-Type"] = "application/json"; r.headers["X-Hit-Id"] = str(n)
    if vary: r.headers["Vary"] = "X-Tenant"
    return r
@app.route("/p/<id>", methods=["GET", "POST"], strict_slashes=False)
@cache.cached(timeout=60)
def p(id): return respond()
@app.route("/v/<id>", strict_slashes=False)
@cache.cached(timeout=60)
def v(id): return respond(vary=True)
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ["PORT"]), threaded=True)
