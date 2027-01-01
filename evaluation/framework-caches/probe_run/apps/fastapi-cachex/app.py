import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from echo_py import build
from fastapi import FastAPI, Request, Response
from fastapi_cachex import BackendProxy, cache
from fastapi_cachex.backends import MemoryBackend
app = FastAPI()
BackendProxy.set(MemoryBackend())
async def respond(request: Request, response: Response, vary=False):
    body = (await request.body()).decode()
    n, obj = build(request.method, request.url.path, request.url.query, request.headers, body)
    response.headers["X-Hit-Id"] = str(n)
    if vary: response.headers["Vary"] = "X-Tenant"
    return obj
@app.api_route("/p/{id}/", methods=["GET", "HEAD"])
@app.api_route("/p/{id}", methods=["GET", "HEAD"])
@cache(ttl=60)
async def p(id: str, request: Request, response: Response): return await respond(request, response)
@app.post("/p/{id}")
@cache(ttl=60)
async def pp(id: str, request: Request, response: Response): return await respond(request, response)
@app.get("/v/{id}")
@cache(ttl=60)
async def v(id: str, request: Request, response: Response): return await respond(request, response, vary=True)
