# Made-up DRF copy of the Flagsmith pattern: key auth in an authentication class, flags view with vary_on_headers above cache_page.
from django.conf import settings
settings.configure(DEBUG=False, SECRET_KEY='x', ROOT_URLCONF=__name__, ALLOWED_HOSTS=['*'], INSTALLED_APPS=['rest_framework'], MIDDLEWARE=[],
  CACHES={'default':{'BACKEND':'django.core.cache.backends.locmem.LocMemCache'}}, REST_FRAMEWORK={'DEFAULT_PERMISSION_CLASSES':[]})
import django; django.setup()
from django.urls import path
from django.test import Client
from django.core.cache import cache
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_headers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.authentication import BaseAuthentication
ENVS={'envA':{'flag':'on'},'envB':{'flag':'off'}}
class KeyAuth(BaseAuthentication):
    def authenticate(self, request):
        k=request.META.get('HTTP_X_ENVIRONMENT_KEY'); request.environment=k; return (None, None)
runs=[]
class Flags(APIView):
    authentication_classes=[KeyAuth]
    @method_decorator(vary_on_headers("X_ENVIRONMENT_KEY"))
    @method_decorator(cache_page(60))
    def get(self, request):
        runs.append(1); return Response(ENVS[request.environment])
urlpatterns=[path('flags/',Flags.as_view())]
cache.clear(); c=Client()
a=c.get('/flags/',HTTP_X_ENVIRONMENT_KEY='envA'); b=c.get('/flags/',HTTP_X_ENVIRONMENT_KEY='envB')
print(django.get_version(),'view runs',len(runs),'envA ->',a.content.decode(),'| envB ->',b.content.decode())
