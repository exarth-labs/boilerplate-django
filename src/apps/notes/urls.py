from django.urls import path

from .views import NoteCreateView, NoteDeleteView, NoteDetailView, NoteListView, NoteUpdateView

app_name = 'notes'

urlpatterns = [
    path('', NoteListView.as_view(), name='note_list'),
    path('add/', NoteCreateView.as_view(), name='note_create'),
    path('<int:pk>/', NoteDetailView.as_view(), name='note_detail'),
    path('<int:pk>/change/', NoteUpdateView.as_view(), name='note_update'),
    path('<int:pk>/delete/', NoteDeleteView.as_view(), name='note_delete'),
]
