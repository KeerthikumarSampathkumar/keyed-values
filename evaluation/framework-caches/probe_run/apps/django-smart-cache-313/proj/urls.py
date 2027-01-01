import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from django.http import HttpResponse
from django.urls import path
from django.views.decorators.csrf import csrf_exempt
from django_smart_cache.decorators import smart_cache
from echo_py import build
def respond(request, vary=False):
    n, obj = build(request.method, request.path, request.META.get("QUERY_STRING", ""), request.headers, request.body.decode())
    r = HttpResponse(json.dumps(obj), content_type="application/json"); r["X-Hit-Id"] = str(n)
    if vary: r["Vary"] = "X-Tenant"
    return r
@csrf_exempt
@smart_cache(timeout=60)
def p(request, id): return respond(request)
@smart_cache(timeout=60)
def v(request, id): return respond(request, vary=True)
urlpatterns = [path("p/<str:id>", p), path("p/<str:id>/", p), path("v/<str:id>", v)]
