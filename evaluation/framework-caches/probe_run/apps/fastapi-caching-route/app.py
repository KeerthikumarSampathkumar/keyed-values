import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from echo_py import build
from aiocache import SimpleMemoryCache
from fastapi import APIRouter, FastAPI, Request, Response
from fastapi_caching_route import CachingRoute, FastAPICache
router = APIRouter(route_class=CachingRoute)
cache = FastAPICache(SimpleMemoryCache())
async def respond(request: Request, response: Response, vary=False):
    body = (await request.body()).decode()
    n, obj = build(request.method, request.url.path, request.url.query, request.headers, body)
    response.headers["X-Hit-Id"] = str(n)
    if vary: response.headers["Vary"] = "X-Tenant"
    return obj
@cache()
@router.api_route("/p/{id}/", methods=["GET", "HEAD"])
@router.api_route("/p/{id}", methods=["GET", "HEAD"])
async def p(id: str, request: Request, response: Response): return await respond(request, response)
@cache()
@router.post("/p/{id}")
async def pp(id: str, request: Request, response: Response): return await respond(request, response)
@cache()
@router.get("/v/{id}")
async def v(id: str, request: Request, response: Response): return await respond(request, response, vary=True)
app = FastAPI()
app.include_router(router)
