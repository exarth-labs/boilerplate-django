---
name: new-project
description: Turn a copy of this boilerplate into a new project - name, logo, settings, README and a clean first commit.
argument-hint: "[project name]"
disable-model-invocation: true
---

# Start a new project: $ARGUMENTS

Work in a copy, never in the boilerplate itself. If `git remote -v` still shows the boilerplate, stop and give the person these commands to run first:

```bash
git clone --depth 1 <boilerplate-url> <new-folder>
cd <new-folder>
rm -rf .git
git init -b main
```

## 1. Ask, in one message

- The project's name, and one sentence on what it does.
- Is the repository public or private, and which license?
- Can visitors sign up by themselves? (Off by default.)
- Is Google login needed? (Off until keys are added.)
- What is the main colour? One of the names in `BRAND_COLORS` in `root/settings/base.py`.
- Is there a logo and a favicon? Otherwise the Exarth logo stays, which is wrong for a client's site.

## 2. Change

| What | Where |
|---|---|
| Name and purpose | First lines of `README.md` and `CLAUDE.md`. Remove "This repository is public" if it is not, but keep the rule about secrets |
| Name in `/admin/` | `site_title`, `site_header`, `site_brand` and `copyright` in `JAZZMIN_SETTINGS` in `root/settings/base.py` |
| Name on the site and in emails | The Site settings page, after the start. For a new default: `name` and `short_name` in `src/core/models.py`, then `python manage.py makemigrations core` |
| Main colour | `BRAND_COLOR` in `root/settings/base.py`. The pages, `/admin/` and emails all follow it |
| Logo and favicon | `logo-light-theme.png`, `logo-dark-theme.png` and `favicon.png` in `static/img/`, with the same file names |
| Home page | `src/website/templates/website/index.html`. Use only text the person gave |
| Titles in the scripts | First lines of the files in `docs/bash/` |
| License | The new project's own. Keep the boilerplate's MIT text beside it, for example as `LICENSE-boilerplate`: the license asks for that |

Remove the example module `notes` when the first real module is in, see "The example module" in `README.md`.

Keep what the project does not use yet, such as sign-up and Google login: they are off by a setting. Ask before removing an app.

## 3. Start

1. The person copies `docs/configs/.env.example` to `.env`. Do not open `.env` yourself.
2. Make a virtual environment and install `requirements.txt`, after the person says yes.
3. Run `python manage.py migrate`, `python manage.py check` and `python manage.py test`.
4. The person runs `python manage.py createsuperuser` and types the password.

A server needs its own new `SECRET_KEY` and `FIELD_ENCRYPTION_KEYS`. Never reuse them from another project. `docs/configs/.env.production` shows how to make them.

## 4. Finish

- Search for `boilerplate` and `Exarth` and show the person what is left.
- Show the changes. Make the first commit only after a yes.
- Then add the first real part with `/add-module`.
