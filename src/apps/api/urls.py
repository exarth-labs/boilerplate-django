from django.urls import path

from .views import ApiKeyDeleteView, ApiKeyListView

app_name = 'api'

urlpatterns = [
    path('', ApiKeyListView.as_view(), name='key_list'),
    path('<int:pk>/delete/', ApiKeyDeleteView.as_view(), name='key_delete'),
]
