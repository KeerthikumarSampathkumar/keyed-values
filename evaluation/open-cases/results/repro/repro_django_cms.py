"""B2 reproduction for GHSA-m7hp-ffpv-6jhv on the latest released django-cms (5.1.3), made-up two-site project, locmem cache, sqlite.
Two callers are the same user asking about two sites; the only difference is the site. Expected by the advisory: a user with rights on
site A only should get False for site B; the bug is True after site A has been asked first.
usage: python3 repro_django_cms.py   (in an environment with django-cms installed)"""
import os
import sys
import tempfile

tpl = tempfile.mkdtemp()
open(os.path.join(tpl, "base.html"), "w").write("{% load cms_tags sekizai_tags %}{% render_block 'css' %}{% placeholder 'content' %}{% render_block 'js' %}")
from django.conf import settings

settings.configure(
    DEBUG=False, SECRET_KEY="x", ALLOWED_HOSTS=["*"], SITE_ID=1, USE_TZ=True, ROOT_URLCONF="cms.test_utils.project.urls_for_apphook_tests"
    if False else __name__, LANGUAGE_CODE="en", LANGUAGES=[("en", "English")],
    INSTALLED_APPS=["django.contrib.auth", "django.contrib.contenttypes", "django.contrib.sessions", "django.contrib.sites",
                    "django.contrib.messages", "django.contrib.admin", "cms", "menus", "treebeard", "sekizai"],
    MIDDLEWARE=["django.contrib.sessions.middleware.SessionMiddleware", "django.contrib.auth.middleware.AuthenticationMiddleware",
                "django.contrib.messages.middleware.MessageMiddleware"],
    TEMPLATES=[{"BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [tpl], "APP_DIRS": True,
                "OPTIONS": {"context_processors": ["django.template.context_processors.request", "django.contrib.auth.context_processors.auth",
                                                   "django.contrib.messages.context_processors.messages", "sekizai.context_processors.sekizai",
                                                   "cms.context_processors.cms_settings"]}}],
    CMS_TEMPLATES=[("base.html", "base")], CMS_PERMISSION=True, DEFAULT_AUTO_FIELD="django.db.models.AutoField",
    CMS_CONFIRM_VERSION4=True,
    LANGUAGES_CMS={1: [{"code": "en", "name": "English"}]},
    CMS_LANGUAGES={1: [{"code": "en", "name": "English"}], 2: [{"code": "en", "name": "English"}]},
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
    DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
)
urlpatterns = []
import django

django.setup()
from django.core.management import call_command

call_command("migrate", verbosity=0)
from django.contrib.auth import get_user_model
from django.contrib.sites.models import Site
from django.core.cache import cache

from cms.api import create_page
from cms.models import PagePermission
from cms.utils.page_permissions import user_can_change_at_least_one_page

site_a = Site.objects.get(pk=1)
site_b = Site.objects.create(domain="b.example.com", name="B")
page_a = create_page("A home", "base.html", "en", site=site_a)
page_b = create_page("B home", "base.html", "en", site=site_b)
User = get_user_model()
u = User.objects.create_user("editor", password="x", is_staff=True)
from django.contrib.auth.models import Permission
u.user_permissions.add(*Permission.objects.filter(content_type__app_label="cms", content_type__model="page"))
PagePermission.objects.create(user=u, page=page_a, can_change=True, can_add=True, can_delete=True, can_publish=True,
                              can_change_advanced_settings=True, can_change_permissions=True, can_move_page=True, can_view=True, grant_on=5)


def ask(user, site):
    return bool(user_can_change_at_least_one_page(user, site))


def fresh(user):
    return User.objects.get(pk=user.pk)


import cms

out = {"django_cms": cms.__version__}
cache.clear()
out["control_B_only_cold_cache"] = ask(fresh(u), site_b)           # a cold cache, site B only: should be False
cache.clear()
out["A_first"] = ask(fresh(u), site_a)                              # should be True
out["B_after_A"] = ask(fresh(u), site_b)                            # should be False; the advisory says True
out["reproduces"] = bool(out["A_first"] and not out["control_B_only_cold_cache"] and out["B_after_A"])
print(out)
