# Django Boilerplate

A starting point for new Django projects: accounts, groups and permissions, an email log and reusable list, form and delete views.

> **Version 2 is in progress.** Pages have no design yet, and migrations are not in the repo yet. Do not use this branch in a live project.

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

python manage.py makemigrations core accounts whisper
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Then open `http://localhost:8000/`. The admin is at `/admin/`.

`docs/bash/setup.sh` runs the same steps. There is no default user or password: `createsuperuser` asks you for them.

## Settings

Settings are read from `.env`. `docs/configs/.env.example` is for your computer and `docs/configs/.env.production` for a server.

| Variable | Use |
|---|---|
| `SECRET_KEY` | Required. Use a different long random value for each project and server |
| `DEBUG` | `True` only on your computer |
| `ENVIRONMENT` | `local` uses SQLite, `server` uses the `DB_*` values |
| `DOMAIN`, `PROTOCOL`, `ALLOWED_HOSTS` | The address of the site |
| `SIGNUP_ENABLED` | `True` lets visitors create their own account. Off by default |
| `EMAIL_*`, `DEFAULT_FROM_EMAIL` | SMTP account that sends the emails |

## Folders

| Path | Holds |
|---|---|
| `root/` | Settings and main URLs |
| `src/core/` | Shared view mixins, template tags and the app name and logo record |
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

## License

MIT. See [LICENSE](LICENSE).
