---
name: add-module
description: Add a new app with list, form and delete pages, permissions, menu link and tests. Use when asked for a new module, app, section or CRUD pages.
argument-hint: "[name]"
---

# Add a module: $ARGUMENTS

First settle these with the person if they have not said: the fields, who may see and change the rows, and whether each row belongs to one person. Do not guess them.

The code below is a complete example called `notes`, with the model `Note`. Replace the names and fields.

## 1. App

Make `src/apps/notes/` with empty `__init__.py`, `migrations/__init__.py` and `tests/__init__.py`.

`apps.py`
```python
from django.apps import AppConfig


class NotesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'src.apps.notes'
```

`models.py`
```python
from django.db import models


class Note(models.Model):
    title = models.CharField(max_length=120)
    text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return self.title
```

Add `'src.apps.notes.apps.NotesConfig'` to `INSTALLED_APPS` in `root/settings/base.py`, beside the other `src.apps`. Then run `python manage.py makemigrations notes` and read the new file.

## 2. Views

`filters.py`
```python
import django_filters
from django.forms import TextInput

from .models import Note


class NoteFilter(django_filters.FilterSet):
    title = django_filters.CharFilter(lookup_expr='icontains', widget=TextInput(attrs={'placeholder': 'Search title'}))

    class Meta:
        model = Note
        fields = ['title']
```

`views.py`
```python
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import reverse_lazy
from django.views.generic import DeleteView

from src.core.mixins import CoreCreateViewMixin, CoreListViewMixin, CoreUpdateViewMixin, CustomPermissionMixin

from .filters import NoteFilter
from .models import Note


class NoteListView(CoreListViewMixin):
    model = Note
    permission_prefix = 'notes'
    filter_class = NoteFilter


class NoteCreateView(SuccessMessageMixin, CoreCreateViewMixin):
    model = Note
    permission_prefix = 'notes'
    fields = ['title', 'text']
    success_url = reverse_lazy('notes:note_list')
    success_message = 'The note is saved.'


class NoteUpdateView(SuccessMessageMixin, CoreUpdateViewMixin):
    model = Note
    permission_prefix = 'notes'
    fields = ['title', 'text']
    success_url = reverse_lazy('notes:note_list')
    success_message = 'The note is saved.'


class NoteDeleteView(CustomPermissionMixin, SuccessMessageMixin, DeleteView):
    model = Note
    permission_prefix = 'notes'
    permission_action = 'delete'
    success_url = reverse_lazy('notes:note_list')
    success_message = 'The note is deleted.'
```

- Pages for staff only: put `StaffMixin` from `src/services/accounts/mixins.py` first in each class.
- Rows that belong to a person: add an `owner` foreign key and set it in `form_valid`. Return only `filter(owner=self.request.user)` from `get_qs` in the list and from `get_queryset` in the other views.
- A list that shows a related record: return the queryset with `select_related` from `get_qs`.

`urls.py`
```python
from django.urls import path

from .views import NoteCreateView, NoteDeleteView, NoteListView, NoteUpdateView

app_name = 'notes'

urlpatterns = [
    path('', NoteListView.as_view(), name='note_list'),
    path('add/', NoteCreateView.as_view(), name='note_create'),
    path('<int:pk>/change/', NoteUpdateView.as_view(), name='note_update'),
    path('<int:pk>/delete/', NoteDeleteView.as_view(), name='note_delete'),
]
```

Add `path('notes/', include('src.apps.notes.urls'))` to `root/urls.py`.

## 3. Pages

In `src/apps/notes/templates/notes/`:

`note_list.html`
```django
{% extends 'include/base/base_list.html' %}
{% load core_tags %}
{% block toolbar_actions %}
    {% if perms.notes.add_note %}<a class="btn btn-primary" href="{% url 'notes:note_create' %}">{% icon 'plus' %} Add note</a>{% endif %}
{% endblock %}
{% block sub_content %}
    <thead><tr><th>Title</th><th>Added</th><th><span class="visually-hidden">Actions</span></th></tr></thead>
    <tbody>
    {% for note in object_list %}
        <tr>
            <td data-label="Title">{% if perms.notes.change_note %}<a href="{% url 'notes:note_update' note.pk %}">{{ note }}</a>{% else %}{{ note }}{% endif %}</td>
            <td class="text-secondary" data-label="Added">{{ note.created_at|date:"j M Y" }}</td>
            <td class="text-md-end">
                {% if perms.notes.delete_note %}<a class="btn btn-icon" href="{% url 'notes:note_delete' note.pk %}" data-dialog aria-label="Delete {{ note }}">{% icon 'trash' %}</a>{% endif %}
            </td>
        </tr>
    {% endfor %}
    </tbody>
{% endblock %}
```

`note_form.html`
```django
{% extends 'include/base/base_form.html' %}
{% block pretitle %}<div class="page-pretitle"><a class="text-reset" href="{% url 'notes:note_list' %}">Notes</a></div>{% endblock %}
```

`note_confirm_delete.html`
```django
{% extends 'include/base/base_delete.html' %}
{% block cancel_url %}{% url 'notes:note_list' %}{% endblock %}
```

Menu link, in `templates/include/globals/navigation.html`:
```django
{% if perms.notes.view_note %}
    {% url 'notes:note_list' as link %}
    {% include 'include/globals/nav_item.html' with icon_name='inbox' label='Notes' %}
{% endif %}
```

## 4. Access and records

- The group and access pages show the new permissions by themselves. Tell the person which group needs them: until then only superusers see the module.
- Uploads: add a rule to `can_open` in `src/core/media.py`.
- Changes that must be traceable: call `record()` from `src/apps/audit/main.py`.

## 5. Tests

`tests/test_notes.py`
```python
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from src.apps.notes.models import Note

User = get_user_model()
BACKEND = 'django.contrib.auth.backends.ModelBackend'


class NoteTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.editor = User.objects.create_user(username='editor', email='editor@example.com', password='x')
        cls.editor.user_permissions.set(Permission.objects.filter(content_type__app_label='notes'))
        cls.other = User.objects.create_user(username='other', email='other@example.com', password='x')
        cls.note = Note.objects.create(title='First')
        cls.urls = [reverse('notes:note_list'), reverse('notes:note_create'),
                    reverse('notes:note_update', args=[cls.note.pk]), reverse('notes:note_delete', args=[cls.note.pk])]

    def test_only_people_with_the_permission_get_in(self):
        for url in self.urls:
            with self.subTest(url=url):
                self.client.logout()
                self.assertRedirects(self.client.get(url), f"{reverse('account_login')}?next={url}")
                self.client.force_login(self.other, backend=BACKEND)
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {'title': 'Changed'}).status_code, 403)
                self.client.force_login(self.editor, backend=BACKEND)
                self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(Note.objects.get().title, 'First')

    def test_add_change_delete(self):
        self.client.force_login(self.editor, backend=BACKEND)
        self.client.post(self.urls[1], {'title': 'Second'})
        self.assertTrue(Note.objects.filter(title='Second').exists())
        self.client.post(self.urls[2], {'title': 'Changed'})
        self.note.refresh_from_db()
        self.assertEqual(self.note.title, 'Changed')
        self.client.post(self.urls[3])
        self.assertFalse(Note.objects.filter(pk=self.note.pk).exists())

    def test_a_note_needs_a_title(self):
        self.client.force_login(self.editor, backend=BACKEND)
        self.assertEqual(self.client.post(self.urls[1], {'title': ''}).status_code, 200)
        self.assertEqual(Note.objects.count(), 1)

    def test_search(self):
        Note.objects.create(title='Other')
        self.client.force_login(self.editor, backend=BACKEND)
        response = self.client.get(self.urls[0], {'title': 'fir'})
        self.assertEqual(list(response.context['object_list']), [self.note])

    def test_more_rows_do_not_mean_more_queries(self):
        self.client.force_login(self.editor, backend=BACKEND)
        self.client.get(self.urls[0])  # the first page after a login does extra work
        counts = []
        for _ in range(2):
            with CaptureQueriesContext(connection) as queries:
                self.client.get(self.urls[0])
            counts.append(len(queries))
            Note.objects.bulk_create(Note(title=f'Note {number}') for number in range(10))
        self.assertEqual(counts[0], counts[1])
```

Add the list and add pages to the list in `src/core/tests/test_ui.py`.

## 6. Finish

1. Run `python manage.py test src.apps.notes`, then all tests, then `python manage.py makemigrations --check`.
2. Open the pages in a browser: light, dark, 360 px, no rows, a long name.
3. Add the app to the folder tables in `README.md` and `CLAUDE.md`.
4. Tell the person what was built, which group needs the permissions, and what was not checked.
