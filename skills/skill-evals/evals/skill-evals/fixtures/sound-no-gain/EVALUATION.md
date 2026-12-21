# Does `naming-review` help?
12 cases (4 healthy), written before any run. 3 repeats, same model and prompt. One expected finding was wrong; it was
corrected with a note in the case and both conditions were scored again.

| | F1 | Cost |
|---|---|---|
| without | 0.97 ± 0.02 | 1x |
| with | 0.98 ± 0.01 | 1.4x |

**Conclusion:** no measurable gain: the model is already near the ceiling on these cases, and the skill costs 40 % more.
