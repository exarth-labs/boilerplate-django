---
paths:
  - "src/**/*.py"
---

# Speed rules

- One page, a fixed number of queries. Use `select_related` for a foreign key and `prefetch_related` for many rows. Never query inside a loop or from a template.
- Let the database count, sum and filter: `annotate`, `aggregate`, `exists()`. Do not load rows to count them.
- Every list has pages (`paginate_by`) and a fixed order in `Meta.ordering` or the queryset, ending in a unique field.
- Add an index for a column that a list filters or sorts by, and that will hold many rows. Every index slows down writes, so add no others.
- Many rows: `bulk_create`, `bulk_update` or `update`, and `iterator()` to read. They skip `save()` and signals.
- Two people can change one row at the same time. Use `F()` for counters, `select_for_update()` inside `transaction.atomic()` for a check followed by a write, and a unique constraint for "only one".
- A call to another service has a timeout and never runs inside a transaction. Slow work and emails go in a background task: enqueue it in the transaction that saves the row, pass ids, and make it safe to run twice.
- A list opens a form or dialog when it is asked for (`data-dialog`), not one per row.
- Measure before and after a speed change. For a list, test the query count with `assertNumQueries` on 1 row and on many.
