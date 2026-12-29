# Django Boilerplate

A starting point for new Django projects: accounts, groups and permissions, an email log and reusable list, form and delete views.

> **Version 2 is in progress.** Pages have no design yet. Do not use this branch in a live project.

## What is inside

- Django 6.1 on Python 3.12 or newer
- Login by email, password reset and Google login code, with django-allauth
- User list, user forms, groups and permissions for staff
- Email sending over SMTP, with a log and retry
- Crispy Forms (Bootstrap 5) and django-filter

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

Copy `docs/configs/.env.example` for your computer and `docs/configs/.env.production` for a server. The comments in them explain each value. A server does not start if `SECRET_KEY` is missing or short.

Public sign-up is off. Set `SIGNUP_ENABLED=True` to open it.

### On a server

- Run `python manage.py migrate` and `python manage.py collectstatic` on each release. WhiteNoise serves the static files.
- Set `BEHIND_PROXY=True` only if your proxy always sets `X-Forwarded-Proto` itself. Without it, a site behind an HTTPS proxy redirects forever.
- Do not let nginx or a CDN serve the `media/` folder directly. `src/core/media.py` checks who may open each file.

## Migrations

Migrations are part of the code. After a model change, run `python manage.py makemigrations` and commit the new file.

## Folders

| Path | Holds |
|---|---|
| `root/` | Settings and main URLs |
| `src/core/` | Shared view mixins, template tags, access to uploaded files, and the app name and logo record |
| `src/services/accounts/` | Users, groups and permissions |
| `src/services/dashboard/` | Staff home page |
| `src/apps/whisper/` | Email sending and log |
| `src/website/` | Public home page |
| `templates/` | Shared templates and error pages |
| `docs/` | Scripts and `.env` templates |

## Tests

```bash
python manage.py test
```

To run them on PostgreSQL, set `TEST_DATABASE_URL=postgres://user:password@localhost:5432/name` first.

## License

MIT. See [LICENSE](LICENSE).
