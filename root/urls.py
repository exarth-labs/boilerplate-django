from django.apps import apps
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

from src.core.media import media

urlpatterns = []

""" EXTERNAL REQUIRED APPS ----------------------------------------------------------------------------------------- """
urlpatterns += [
    path('admin/', admin.site.urls),
    path('whisper/', include('src.apps.whisper.urls')),
]

""" INTERNAL REQUIRED APPS ----------------------------------------------------------------------------------------- """
urlpatterns += [
    path('', include('src.website.urls', namespace='website')),
    path('dashboard/', include('src.services.dashboard.urls', namespace='dashboard')),
    path('accounts/', include('src.services.accounts.urls', namespace='accounts')),
]

""" ALL AUTH URLS ------------------------------------------------------------------------------------------------------- """

urlpatterns += [
    path('accounts/', include('allauth.urls')),
]

""" MEDIA FILES ----------------------------------------------------------------------------------------- """
urlpatterns += [
    path('media/<path:path>', media),
    path('robots.txt', TemplateView.as_view(template_name="robots.txt", content_type="text/plain")),
]

""" DEVELOPMENT ONLY -------------------------------------------------------------------------------------------- """
if apps.is_installed('django_browser_reload'):
    urlpatterns += [
        path("__reload__/", include("django_browser_reload.urls"))
    ]
