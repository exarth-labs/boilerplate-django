from rest_framework.serializers import ModelSerializer, StringRelatedField
from rest_framework.viewsets import ModelViewSet

from .filters import NoteFilter
from .models import Note


class NoteSerializer(ModelSerializer):
    created_by = StringRelatedField()

    class Meta:
        model = Note
        fields = ['id', 'title', 'text', 'created_by', 'created_at']


class NoteViewSet(ModelViewSet):
    """Login, permissions, limits and pages come from src/apps/api/base.py."""
    queryset = Note.objects.select_related('created_by')
    serializer_class = NoteSerializer
    filterset_class = NoteFilter

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
