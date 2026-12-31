from django.urls import path

from . import health
from .views import SiteSettingsView

app_name = 'core'

urlpatterns = [
    path('health/', health.site, name='health'),
    path('health/worker/', health.worker, name='health_worker'),
    path('site-settings/', SiteSettingsView.as_view(), name='site_settings'),
]
