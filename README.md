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
- Email sending over SMTP, with a log and retry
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

`docs/bash/setup.sh` runs the same steps. There is no default user or password: `createsuperuser` asks you for them.

## Settings

`ENVIRONMENT` in `.env` picks the settings file in `root/settings/`. There is no default.

| `ENVIRONMENT` | Use | Database | Emails |
|---|---|---|---|
| `local` | Your computer, with debug pages | SQLite | Printed in the terminal, or SMTP if `EMAIL_HOST` is set |
| `server` | Any server. HTTPS only, debug pages always off | PostgreSQL | SMTP |
| `test` | Set by `manage.py test`. Does not read `.env` | SQLite in memory, or `TEST_DATABASE_URL` | Kept in memory |

Copy `docs/configs/.env.example` for your computer and `docs/configs/.env.production` for a server. The comments in them explain each value. A server does not start if `SECRET_KEY` is missing or short, or without `FIELD_ENCRYPTION_KEYS`.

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

### On a server

- Run `python manage.py migrate` and `python manage.py collectstatic` on each release. WhiteNoise serves the static files.
- Set `BEHIND_PROXY=True` only if your proxy always sets `X-Forwarded-Proto` itself. Without it, a site behind an HTTPS proxy redirects forever.
- Do not let nginx or a CDN serve the `media/` folder directly. `src/core/media.py` checks who may open each file.

## Pages

Every page extends one layout from `templates/layouts/`: `app.html` (top menu, for logged-in people), `settings.html` (a person's own account), `public.html`, `center.html` (login) or `error.html`.

- **Menu:** add your pages in `templates/include/globals/navigation.html`, each behind the permission its view checks.
- **List, form and delete pages:** extend `base_list.html`, `base_form.html` or `base_delete.html` from `templates/include/base/`. In a list, give every `<td>` a `data-label`: on a phone each row becomes a block.
- **Delete in a dialog:** add `data-dialog` to the link that opens the delete page.
- **Icons:** `{% load core_tags %}{% icon 'users' %}`. `static/img/icons.svg` holds them and says how to add one.
- **Name, logo and favicon:** the Application record in `/admin/`. Until a logo is uploaded, the Exarth logo from `static/img/` is used.
- **Colours and corners:** the `data-bs-theme-*` attributes on `<html>` in `templates/base.html` and `templates/500.html`. The site opens in the light theme until a person picks dark.
- **Look of `/admin/`:** `JAZZMIN_SETTINGS` in `root/settings/base.py`. Colours are Jazzmin's own; add `JAZZMIN_UI_TWEAKS` to change them. Its logo is a file from `static/`, not the one of the Application record.
- Keep scripts and styles in `static/`. Inline ones fail the tests, because the content security policy blocks them. Nothing is loaded from a CDN.

## Migrations

Migrations are part of the code. After a model change, run `python manage.py makemigrations` and commit the new file.

## Work with Claude Code

Open this folder in [Claude Code](https://code.claude.com/docs) and it reads these files by itself. They are also a short guide for people.

| File | Holds |
|---|---|
| `CLAUDE.md` | What the project is, its commands and folders, and the rules for every change |
| `.claude/rules/` | Rules for security, speed, pages and tests. Each is read when a matching file is opened |
| `.claude/skills/add-module/` | `/add-module notes` adds an app with list, form and delete pages, permissions and tests |
| `.claude/skills/new-project/` | `/new-project "My site"` turns a copy of this repository into a new project |
| `.claude/settings.json` | Claude's file tools may not open `.env`, the local database or uploads, and it asks before `git push` |

Your own notes go in `CLAUDE.local.md`, which git ignores.

## Folders

| Path | Holds |
|---|---|
| `root/` | Settings and main URLs |
| `src/core/` | Shared view mixins, template tags, access to uploaded files, and the app name and logo record |
| `src/services/accounts/` | Users, groups and permissions |
| `src/services/dashboard/` | Staff home page |
| `src/apps/audit/` | Audit log |
| `src/apps/whisper/` | Email sending and log |
| `src/website/` | Public home page |
| `templates/` | Layouts, shared parts, login and error pages |
| `static/` | Tabler, icons, and our own CSS and JavaScript |
| `docs/` | Scripts and `.env` templates |

## Tests

```bash
python manage.py test
```

To run them on PostgreSQL, set `TEST_DATABASE_URL=postgres://user:password@localhost:5432/name` first.

## License

MIT. See [LICENSE](LICENSE).
