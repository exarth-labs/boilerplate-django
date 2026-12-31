---
paths:
  - "templates/**"
  - "src/**/templates/**"
  - "static/css/**"
  - "static/js/**"
---

# Page rules

- Extend a layout from `templates/layouts/`, or `base_list.html`, `base_form.html` or `base_delete.html` from `templates/include/base/`. Copy the closest page.
- Use Tabler's own classes first. Our few extra rules are in `static/css/app.css`, our behaviour in `static/js/app.js`. Do not edit `static/vendor/`.
- No `<style>`, `style="..."`, `onclick="..."` or inline `<script>`. No address outside our site for a file.
- One `<h1>` on a page: the `title` block makes it.
- In a list, give each `<td>` a `data-label`: on a phone each row becomes a block. The first cell links to the record.
- Icons: `{% load core_tags %}{% icon 'users' %}`. Only names in `static/img/icons.svg` work, and its first lines say how to add one. A button with only an icon needs an `aria-label`.
- Dates: `j M Y`, with `, H:i` when the time matters. Empty values: `|check_null`.
- A menu link goes in `templates/include/globals/navigation.html`, behind the same permission as its view.
- Buttons say what happens: "Add group", not "Submit". Write errors that say what to do next.
- Look at the page in light, dark and at 360 px, with no rows, one row and a very long name.
