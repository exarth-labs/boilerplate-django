---
paths:
  - "src/**/*.py"
  - "root/**/*.py"
---

# Security rules

**Who may do what**
- Every view starts with a check. Use a mixin from `src/core/mixins.py` with `permission_prefix` set to the app label. Add `StaffMixin` or `SuperUserMixin` from `src/services/accounts/mixins.py`, on the left, for pages only they may see.
- `CustomPermissionMixin` allows every row of a model. If rows belong to a person, also filter the queryset by `request.user`, for the list and for the single page, so another person's row gives 404.
- Before code edits, deletes or sets the password of a user, call `can_manage_user(actor, target)`. Only superusers change staff status, groups and permissions.
- Give permissions through groups. Never check a group's name in code.
- A new upload folder is closed until it has a rule in `can_open` in `src/core/media.py`.

**What comes in**
- Read input through a form or filter with a named list of fields, never `fields = '__all__'`.
- Changes happen by POST, never GET.
- No SQL built from strings, no `mark_safe` or `|safe` on text a person typed.
- Redirect only to a named URL. Check any address that came from the request with `url_has_allowed_host_and_scheme`.

**Secrets and logs**
- Secrets come from `.env` through `root/settings/`. A new one also gets an empty line in both files in `docs/configs/`.
- Store tokens and ID numbers in `EncryptedTextField`. Such a field cannot be searched.
- Never put passwords, codes, tokens or encrypted values in logs, error messages, emails or `record()`.
- Record changes to access, money and settings with `record()`. `update()` and `bulk_create()` send no signals, so call it yourself after them.

**API**
- Every address keeps the default key, permission and limit from `src/apps/api/base.py`. An open address is a decision to ask about.
- A serializer names its fields. Set the owner in `perform_create`, never from the request.
- A view without a `queryset` must set its own `permission_classes`.

**Login**
- Do not add a second login page or skip allauth: lockout and two-factor login live there.
- When code changes `user.email`, call `drop_old_addresses` from `src/services/accounts/emails.py`. Without it the old address can still reset the password.
- Do not weaken `SECURE_CSP`, cookies, HTTPS or two-factor settings to make something work. Say what is blocked and ask.
