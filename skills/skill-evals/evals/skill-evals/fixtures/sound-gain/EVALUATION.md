# Does `access-check` help?
14 cases (5 healthy, 4 held out), written and committed before any run (commit 81ac). 3 repeats, same model and prompt.

| | Recall | Precision | Cost |
|---|---|---|---|
| without | 0.71 ± 0.03 | 0.90 ± 0.02 | 1x |
| with | 0.96 ± 0.02 | 0.91 ± 0.03 | 1.3x |

**Conclusion:** on these cases, with this model, the skill finds more problems with no more false alarms, at 1.3 times the
cost. Not covered: projects of more than 20 files; other models.
