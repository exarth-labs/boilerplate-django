---
name: add-module
description: Add a new app with list, form and delete pages, permissions, menu link and tests. Use when asked for a new module, app, section or CRUD pages.
argument-hint: "[name]"
---

# Add a module: $ARGUMENTS

First settle these with the person if they have not said: the fields, who may see and change the rows, and whether each row belongs to one person. Do not guess them.

`src/apps/notes/` is a complete, tested example with the model `Note`. Copy it, do not write a module from memory.

## 1. Copy

```bash
cp -R src/apps/notes src/apps/<name>
rm src/apps/<name>/migrations/0*.py
```

Rename the files, `templates/notes/` and every `notes`, `note`, `Notes` and `Note` in the copy to the new names. `grep -rni note src/apps/<name>` must then find nothing.

| File | Change |
|---|---|
| `models.py` | The fields. Keep a fixed `ordering` that ends in a unique field. Keep `created_by` if it matters who added a row |
| `filters.py` | What people search for. Text fields need a placeholder, selects an `empty_label` |
| `views.py` | `fields` in the add and edit views: name each one. `permission_prefix` is the app's name |
| `api.py` | `fields`, and `read_only_fields` for what a program may not set. Delete the file if the module needs no API |
| `admin.py` | `list_display` and `search_fields` |
| `templates/` | The columns of the list and the details page. Every `<td>` keeps its `data-label` |
| `tests/` | Values that fit the new fields, for the pages and the API |

## 2. Who may do what

- Pages for staff only: put `StaffMixin` from `src/services/accounts/mixins.py` first in each view. In the API this is not checked, so give staff-only permissions to staff groups only.
- Rows that belong to a person: return only `filter(created_by=self.request.user)`. In the list that goes in `get_qs`, and in every other view and the API viewset in `get_queryset`. Test that another person gets 404 in all of them.
- A list that shows a related record: add it to `select_related` in the view and in the API.

## 3. Connect

Add the new module beside `notes` in each of these places:

1. `INSTALLED_APPS` and the `JAZZMIN_SETTINGS` lists in `root/settings/base.py`
2. `root/urls.py`
3. `templates/include/globals/navigation.html`, behind its `view` permission. The icon must be in `static/img/icons.svg`
4. `src/apps/api/routes.py`, if it has an API
5. The page list in `src/core/tests/test_ui.py`, and the model in `src/core/tests/test_every_url.py`
6. The folder tables in `README.md` and `CLAUDE.md`

Then run `python manage.py makemigrations <name>` and read the new file.

## 4. When the module needs more

- Emails: `send_email()` from `src/apps/whisper/main.py`.
- Slow work: a task, see `src/apps/whisper/tasks.py`. A task gets ids, not objects, and must be safe to run twice.
- Uploads: a rule in `can_open` in `src/core/media.py`.
- Changes that must be traceable: `record()` from `src/apps/audit/main.py`.

## 5. Finish

1. Run `python manage.py test src.apps.<name>`, then all tests, then `python manage.py makemigrations --check`.
2. Open the pages in a browser: light, dark, 360 px, no rows, a long name.
3. Tell the person what was built, which group needs the new permissions (until then only superusers see the module), and what was not checked.
