# Django Boilerplate

A starting point for new Django projects: accounts, groups and permissions, an email log and reusable list, form and delete views.

> **Version 2 is in progress.** Do not use this branch in a live project.

## What is inside

- Django 6.1 on Python 3.12 or newer
- Login by confirmed email, sign-up, password reset, email change and Google login code, with django-allauth
- A profile page for everyone: name, phone, photo, email and password
- Two-factor login with an app or a passkey, recovery codes, login by emailed code, lockout, automatic logout and a list of your devices
- An audit log of logins, failed logins, and changes to users, groups and permissions
- User list and forms for staff, groups and permissions for superusers
- Emails in the background over SMTP, with a log and automatic retry
- Background tasks with Django's own task system and a worker that keeps them in the database
- An API with keys that expire, limits, and the same permissions as the pages
- A page for the site's name, logo and contact details, and health checks for a monitor
- An example module with pages, API and tests, made to be copied
- Pages built with [Tabler](https://tabler.io) (Bootstrap 5): top menu, light and dark theme, phone layout, error pages
- `/admin/` with [Jazzmin](https://github.com/farridav/django-jazzmin)
- Crispy Forms and django-filter

## Start

```bash
git clone <repository-url>
cd <folder>

python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp docs/configs/.env.example .env

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Then open `http://localhost:8000/`. The admin is at `/admin/`.

To see the pages with something in them, run `python manage.py fake_data`. It adds fake people, groups, notes, emails and log lines, and `python manage.py fake_data --delete` removes only those. It refuses to run on a server.

`docs/bash/setup.sh` runs the same steps. There is no default user or password: `createsuperuser` asks you for them.

## Settings

`ENVIRONMENT` in `.env` picks the settings file in `root/settings/`. There is no default.

| `ENVIRONMENT` | Use | Database | Emails |
|---|---|---|---|
| `local` | Your computer, with debug pages | SQLite | Printed in the terminal, or SMTP if `EMAIL_HOST` is set |
| `server` | Any server. HTTPS only, debug pages always off | PostgreSQL | SMTP |
| `test` | Set by `manage.py test`. Does not read `.env` | SQLite in memory, or `TEST_DATABASE_URL` | Kept in memory |

Copy `docs/configs/.env.example` for your computer and `docs/configs/.env.production` for a server. The comments in them explain each value. A server does not start if `SECRET_KEY` is missing or short, or without `FIELD_ENCRYPTION_KEYS` or an `https` `SITE_URL`.

### Accounts

- Public sign-up is off. Set `SIGNUP_ENABLED=True` to open it.
- People log in only after they open the link sent to their email. On your computer the link is printed in the terminal. The user made by `createsuperuser` counts as confirmed.
- After login, staff go to the dashboard and everyone else to their profile. Change this in `CrossAuthView`.
- Give permissions through groups, and use extra permissions only for exceptions. Only superusers do this. Staff can manage only users who have no permission that they lack.
- The group and access pages show the permissions of every new model by themselves. Hide an app in `HIDDEN_APPS` in `src/services/accounts/permissions.py`.
- Nobody can delete, deactivate or demote themselves, so one superuser always stays.
- Phone numbers need a country code, for example `+1 202 555 0123`.

### Security

- **Two-factor login:** staff and superusers reach only their account pages until they add an authenticator app or a passkey. Others may add one. `STAFF_2FA_REQUIRED=False` turns the rule off, as `.env.example` does for your computer.
- **Lost phone:** the person logs in with a recovery code. Without one, a superuser deletes their records under MFA in `/admin/`.
- **Passkeys** need HTTPS. On your computer open `http://localhost:8000`, not `127.0.0.1`.
- **Lockout:** five wrong passwords or codes close that account's login for five minutes. `/admin/` uses the same login page.
- **Automatic logout:** after `SESSION_IDLE_MINUTES` (60) without a click, and when the browser closes.
- **Content security policy:** browsers load only our own files. Add other addresses to `SECURE_CSP` in `root/settings/base.py`.
- **Encrypted fields:** use `EncryptedTextField` from `src/core/encryption.py` for values such as ID numbers or tokens. They cannot be searched. Keep a copy of `FIELD_ENCRYPTION_KEYS` outside the server: without it these values and all authenticator apps are lost.
- **Audit log:** at `/audit/`, for staff with the `view_auditevent` permission. It is read only, also in `/admin/`. It watches users and groups: add your own events with `record()` from `src/apps/audit/main.py`, never with secrets in them. Run `python manage.py delete_old_audit_events --days 365` from time to time.
- **Behind a proxy:** set `BEHIND_PROXY=True` and `PROXY_COUNT`. With a wrong value, the login limits count the wrong address.

### Emails and background tasks

```python
from src.apps.whisper.main import send_email

send_email('Your invoice', 'It is ready.', ['sam@example.com'], link=reverse('invoices:detail', args=[5]), link_text='Open invoice')
```

- Each person gets their own email. All of them are listed at `/whisper/email/list/`, with a button to send a failed one again. Never put a password, a code or a login link in one: people with access to the log can read it.
- **On your computer** a task runs at once. **On a server** it waits in the database for a worker, so run `python manage.py db_worker` all the time beside the site, for example as a second systemd service. Without it no such email leaves. You may run more than one.
- A failed email is tried three times, after 5 and 10 minutes. Login codes and password links do not wait in the queue: allauth sends them itself.
- For your own slow work, write a function with `@task`, as in `src/apps/whisper/tasks.py`.
- Run `python manage.py prune_db_task_results` from time to time. It deletes finished tasks older than 14 days.

### API

Every address starts with `/api/v1/` and needs a key: `curl -H "Authorization: Bearer <key>" https://example.com/api/v1/notes/`

- People with the permission "Can add API key" make keys on their account page. A key is shown once, stops after 30, 90 or 365 days, and does only what its owner may do. Taking the permission away stops the person's keys.
- Answers are JSON, 50 rows a page (`?page=2`, `?page_size=200` at most), with the same search fields as the page. The limit is 120 calls a minute for each person.
- Add an address by registering a viewset in `src/apps/api/routes.py`. The rules in `src/apps/api/base.py` then apply by themselves.

### Health checks

| Address | 200 means | Otherwise 503 |
|---|---|---|
| `/health/` | The site and its database work | Use this one for a load balancer |
| `/health/worker/` | No background task waits longer than 10 minutes | The worker is stopped or too slow. Use it for an alert only |

They need no login and answer over plain HTTP too, but the host name must be in `ALLOWED_HOSTS`.

### On a server

- Set `SITE_URL`, the address used in emails, and keep `python manage.py db_worker` running.
- Run `python manage.py migrate` and `python manage.py collectstatic` on each release. WhiteNoise serves the static files.
- Set `BEHIND_PROXY=True` only if your proxy always sets `X-Forwarded-Proto` itself. Without it, a site behind an HTTPS proxy redirects forever.
- Do not let nginx or a CDN serve the `media/` folder directly. `src/core/media.py` checks who may open each file.

## Pages

Every page extends one layout from `templates/layouts/`: `app.html` (top menu, for logged-in people), `settings.html` (a person's own account), `public.html`, `center.html` (login) or `error.html`.

- **Menu:** add your pages in `templates/include/globals/navigation.html`, each behind the permission its view checks.
- **List, form and delete pages:** extend `base_list.html`, `base_form.html` or `base_delete.html` from `templates/include/base/`. In a list, give every `<td>` a `data-label`: on a phone each row becomes a block.
- **Delete in a dialog:** add `data-dialog` to the link that opens the delete page.
- **Icons:** `{% load core_tags %}{% icon 'users' %}`. `static/img/icons.svg` holds them and says how to add one.
- **Name, logo and favicon:** the Site settings page, for superusers. Until a logo is uploaded, the Exarth logo from `static/img/` is used.
- **Main colour:** `BRAND_COLOR` in `root/settings/base.py`, for the pages, `/admin/` and emails together.
- **Greys and corners:** the other `data-bs-theme-*` attributes on `<html>` in `templates/base.html` and `templates/500.html`. The site opens in the light theme until a person picks dark.
- **Look of `/admin/`:** `JAZZMIN_SETTINGS` in `root/settings/base.py`. The main colour comes from `BRAND_COLOR`; add other changes to `JAZZMIN_UI_TWEAKS`. Its logo is a file from `static/`, not the one from the Site settings page.
- Keep scripts and styles in `static/`. Inline ones fail the tests, because the content security policy blocks them. Nothing is loaded from a CDN.

## The example module

`src/apps/notes/` shows every part of a module: model, filter, pages, API, admin, menu link and tests. Copy it for your own, by hand or with `/add-module` in Claude Code.

To remove it, delete the folder and its lines in `root/settings/base.py`, `root/urls.py`, `src/apps/api/routes.py`, `templates/include/globals/navigation.html`, `src/core/management/commands/fake_data.py`, and `test_ui.py` and `test_every_url.py` in `src/core/tests/`. The API and `fake_data` tests use it too, so point them at your own module. If the site ran already, first run `python manage.py migrate notes zero`, which deletes the notes.

## Migrations

Migrations are part of the code. After a model change, run `python manage.py makemigrations` and commit the new file.

## Work with Claude Code

Claude starts every session without knowing the project. The files below tell it what the project is and how to work in it, so you do not have to explain it each time. Open this folder in [Claude Code](https://code.claude.com/docs), start a session and say what you need in your own words.

| Part | When it is used | What it does |
|---|---|---|
| `CLAUDE.md` | Read at the start of every session | The project in short: commands, folders, and the rules for every change |
| `.claude/rules/` | Read when Claude opens a matching file | `security.md` and `performance.md` for Python code, `pages.md` for templates, CSS and JavaScript, `tests.md` for tests |
| `.claude/skills/` | When you type the command | Step-by-step guides for work that repeats, see below |
| `.claude/settings.json` | Always | Claude's file tools may not open `.env`, the local database or uploads, and Claude asks before `git push` |

The first three are instructions. Only `settings.json` blocks anything, and not completely: a script that Claude runs can still read those files. Keep live keys off your computer.

### Commands

| Type | What happens |
|---|---|
| `/add-module invoices` | Claude asks which fields you need and who may see and change them. Then it adds the app with list, form and delete pages, a search, permissions, a menu link and tests, and runs the tests. Claude may also use this guide by itself when you ask for a new module |
| `/new-project "My site"` | Run it in a copy of this repository, not here. Claude asks about the name, license, sign-up and logo, then changes the name, settings and README. It runs only when you type it |

After `/add-module`, give the new permissions to a group on the Groups page. Until then only superusers see the module.

### Change the setup

- **A rule:** edit the file in plain English. Keep `CLAUDE.md` short, because it is read every time, and put details in `.claude/rules/`.
- **A new command:** add `.claude/skills/<name>/SKILL.md`. Copy an existing one to start.
- **Notes only for you:** write them in `CLAUDE.local.md`. Git ignores it.
- Commit changes to these files like code, so the whole team gets them.

## Folders

| Path | Holds |
|---|---|
| `root/` | Settings and main URLs |
| `src/core/` | Shared view mixins, template tags, access to uploaded files, site settings and health checks |
| `src/services/accounts/` | Users, groups and permissions |
| `src/services/dashboard/` | Staff home page |
| `src/apps/audit/` | Audit log |
| `src/apps/whisper/` | Emails and their log |
| `src/apps/api/` | API keys and the rules of the API |
| `src/apps/notes/` | Example module |
| `src/website/` | Public home page |
| `templates/` | Layouts, shared parts, login and error pages |
| `static/` | Tabler, icons, and our own CSS and JavaScript |
| `docs/` | Scripts and `.env` templates |

## Tests

```bash
python manage.py test
```

GitHub runs them when a pull request is merged into `main`, on SQLite and PostgreSQL, and looks for known security problems in the packages (`.github/workflows/tests.yml`). It does not run them before that, so run them yourself before you merge.

To run them on PostgreSQL yourself, set `TEST_DATABASE_URL=postgres://user:password@localhost:5432/name` first.

## License

MIT. See [LICENSE](LICENSE).
