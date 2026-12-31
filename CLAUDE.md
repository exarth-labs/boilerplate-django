# Django boilerplate

A general starting point for Django projects: accounts, groups and permissions, security, an audit log, emails, background tasks, an API and reusable pages. Django 6.1, Python 3.12+, PostgreSQL on a server, SQLite on a computer, Tabler for the pages, Jazzmin for `/admin/`.

This repository is public. Never put a client, a person's data, a key or a private address in code, tests, commits or docs.

## Commands

Run them inside the project's virtual environment.

| Do | Command |
|---|---|
| All tests | `python manage.py test` |
| Tests of one app | `python manage.py test src.services.accounts` |
| Check the settings | `python manage.py check` |
| Run waiting tasks (a server only) | `python manage.py db_worker` |
| After a model change | `python manage.py makemigrations`, then commit the new file |

Tests read no `.env` and send no email. For setup, settings and server notes, read `README.md`.

## Where things are

| Path | Holds |
|---|---|
| `root/settings/` | `base.py` is shared. `local.py`, `server.py` and `test.py` add what differs. `ENVIRONMENT` picks one |
| `src/core/` | `mixins.py` (views with a permission check), `media.py` (who may open an upload), `encryption.py`, template tags |
| `src/services/accounts/` | Users, groups, permissions, login and security |
| `src/services/dashboard/` | Staff home page |
| `src/apps/audit/` | Audit log. Write to it with `record()` from `main.py` |
| `src/apps/whisper/` | Emails and their log. `send_email()` in `main.py` queues one |
| `src/apps/api/` | API keys, the rules of every API address, and `routes.py` |
| `src/apps/notes/` | The example module, made to be copied |
| `templates/` | Layouts, shared parts, login and error pages |

New features go in `src/apps/<name>/`. Parts the whole site needs go in `src/services/<name>/`.

## Always

- Look for an existing mixin, template or tag before you write a new one. The example to copy is `src/apps/notes/`.
- Every view checks a permission on the server. Hiding a link is not a check.
- Every change comes with tests: the normal path, a wrong value, and a person who is not allowed.
- No inline script or style, and nothing from a CDN: the content security policy blocks them and a test fails.
- Change only what was asked. A failing test or check is fixed in the code, not loosened.
- Ask before a push, a merge, a deploy, a delete of data, or a new package.
- If this file and the code disagree, the code is right: correct this file.

## More rules

`.claude/rules/` holds rules for security, speed, pages and tests. Claude loads each one when it opens a matching file. People can read them too.

- `/add-module <name>` adds an app with list, form and delete pages, permissions and tests.
- `/new-project <name>` turns a copy of this repository into a new project.
