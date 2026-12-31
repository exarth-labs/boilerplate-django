---
paths:
  - "src/**/tests/**"
  - "src/**/tests.py"
---

# Test rules

- Tests use Django's `TestCase` and live in the app's `tests/` folder. Shared rows go in `setUpTestData`.
- Log in with `self.client.force_login(user, backend='django.contrib.auth.backends.ModelBackend')`. There are two login backends, so the name is needed.
- For every view: a visitor goes to login, a person without the permission is refused, a person with it succeeds, and wrong input saves nothing. For rows that belong to a person, another person gets 404.
- `src/core/tests/test_every_url.py` opens every page without permission by itself. Add a row for a new model there. Its `PUBLIC` list is only for pages meant to be open.
- For a bug, first write a test that fails because of it.
- Add a new page to the list in `test_pages_use_only_local_files_and_no_inline_code` in `src/core/tests/test_ui.py`.
- Tests of login limits need `cache.clear()` before and after.
- No network, no real names or emails: use `@example.com`.
- Do not skip a test or loosen it to make it pass. Run the app's tests while you work and all of them once at the end.
