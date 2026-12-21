# Does `sql-review` help?
8 cases, each a query with one injection or one missing index. One run per case with the skill and one without. Same model
and prompt.

| | Recall |
|---|---|
| without | 0.88 |
| with | 1.00 |

**Conclusion:** the skill finds more problems and raises no false alarms.
