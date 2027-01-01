import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from contextlib import asynccontextmanager
from echo_py import build
from fastapi import FastAPI, Request, Response
from fastapi_cache import FastAPICache
from fastapi_cache.backends.inmemory import InMemoryBackend
from fastapi_cache.decorator import cache
@asynccontextmanager
async def lifespan(_: FastAPI):
    FastAPICache.init(InMemoryBackend(), prefix="fastapi-cache")
    yield
app = FastAPI(lifespan=lifespan)
async def respond(request: Request, response: Response, vary=False):
    body = (await request.body()).decode()
    n, obj = build(request.method, request.url.path, request.url.query, request.headers, body)
    response.headers["X-Hit-Id"] = str(n)
    if vary: response.headers["Vary"] = "X-Tenant"
    return obj
@app.api_route("/p/{id}/", methods=["GET", "HEAD"])
@app.api_route("/p/{id}", methods=["GET", "HEAD"])
@cache(expire=60)
async def p(id: str, request: Request, response: Response): return await respond(request, response)
@app.post("/p/{id}")
@cache(expire=60)
async def pp(id: str, request: Request, response: Response): return await respond(request, response)
@app.get("/v/{id}")
@cache(expire=60)
async def v(id: str, request: Request, response: Response): return await respond(request, response, vary=True)
