"""Everything under /api/v1/. Register each new viewset here."""
from rest_framework.routers import SimpleRouter

from src.apps.notes.api import NoteViewSet

app_name = 'api_v1'

router = SimpleRouter()
router.register('notes', NoteViewSet, basename='note')

urlpatterns = router.urls
