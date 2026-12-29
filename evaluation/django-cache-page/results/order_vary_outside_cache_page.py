# Minimal made-up copy of the decorator ORDER used in Flagsmith SDK views (vary_on_headers above cache_page), versus the reverse.
import sys
from django.conf import settings
settings.configure(DEBUG=False, SECRET_KEY='x', ROOT_URLCONF=__name__, ALLOWED_HOSTS=['*'], INSTALLED_APPS=[], MIDDLEWARE=[],
  CACHES={'default':{'BACKEND':'django.core.cache.backends.locmem.LocMemCache'}})
import django; django.setup()
from django.http import HttpResponse
from django.urls import path
from django.test import Client
from django.core.cache import cache
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_headers
calls=[]
class Outer(View):   # as in Flagsmith: vary above cache_page
    @method_decorator(vary_on_headers("X_ENVIRONMENT_KEY"))
    @method_decorator(cache_page(60))
    def get(self, request):
        calls.append(1); return HttpResponse(request.headers.get("X-Environment-Key","none"))
class Inner(View):   # reverse: cache_page above vary
    @method_decorator(cache_page(60))
    @method_decorator(vary_on_headers("X_ENVIRONMENT_KEY"))
    def get(self, request):
        calls.append(1); return HttpResponse(request.headers.get("X-Environment-Key","none"))
urlpatterns=[path('o/',Outer.as_view()),path('i/',Inner.as_view())]
for u in ('/o/','/i/'):
    cache.clear(); calls.clear(); c=Client()
    r1=c.get(u,HTTP_X_ENVIRONMENT_KEY='envA'); r2=c.get(u,HTTP_X_ENVIRONMENT_KEY='envB')
    print(u, django.get_version(), 'view runs', len(calls), 'bodies', r1.content.decode(), r2.content.decode(), 'Vary', r1.headers.get('Vary'), r2.headers.get('Vary'))
