from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import DeleteView

from src.core.mixins import (
    CoreCreateViewMixin, CoreDetailViewMixin, CoreListViewMixin, CoreUpdateViewMixin, CustomPermissionMixin,
)

from .filters import NoteFilter
from .models import Note


class NoteListView(CoreListViewMixin):
    model = Note
    permission_prefix = 'notes'
    filter_class = NoteFilter

    def get_qs(self):
        return Note.objects.select_related('created_by')


class NoteDetailView(CoreDetailViewMixin):
    model = Note
    permission_prefix = 'notes'


class NoteCreateView(SuccessMessageMixin, CoreCreateViewMixin):
    model = Note
    permission_prefix = 'notes'
    fields = ['title', 'text']
    success_message = 'The note is saved.'

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)


class NoteUpdateView(SuccessMessageMixin, CoreUpdateViewMixin):
    model = Note
    permission_prefix = 'notes'
    fields = ['title', 'text']
    success_message = 'The note is saved.'


class NoteDeleteView(CustomPermissionMixin, SuccessMessageMixin, DeleteView):
    model = Note
    permission_prefix = 'notes'
    permission_action = 'delete'
    success_url = reverse_lazy('notes:note_list')
    success_message = 'The note is deleted.'
