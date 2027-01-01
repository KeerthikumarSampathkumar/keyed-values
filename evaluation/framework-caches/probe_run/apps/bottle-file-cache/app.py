import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from echo_py import build
import bottle
from bottle_file_cache import cache
def respond(vary=False):
    n, obj = build(bottle.request.method, bottle.request.path, bottle.request.query_string, bottle.request.headers,
                   bottle.request.body.read().decode())
    bottle.response.set_header("X-Hit-Id", str(n)); bottle.response.content_type = "application/json"
    if vary: bottle.response.set_header("Vary", "X-Tenant")
    return json.dumps(obj)
@bottle.route(["/p/<id>", "/p/<id>/"], method=["GET", "HEAD", "POST"])
@cache()
def p(id): return respond()
@bottle.route("/v/<id>")
@cache()
def v(id): return respond(vary=True)
if __name__ == "__main__":
    bottle.run(host="127.0.0.1", port=int(os.environ["PORT"]), quiet=True)
