# Eval report — `skills/structural-review`

- Eval set: `skills/skill-evals/evals/structural-review/evalset.json` (10 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 2 · runs: 40
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.18 · total agent time: 10.9 min
- Created: 2026-12-19T16:14:47 · rescored 2026-12-19T16:15:39

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 1.00 | 1.00 |
| Precision | 0.80 ± 0.08 (0.75–0.86) | 0.86 |
| F1 | 0.89 ± 0.05 (0.86–0.92) | 0.92 |
| False positives / case | 0.3 ± 0.1 (0.2–0.4) | 0.2 |
| Verdict accuracy | 0.85 ± 0.07 (0.80–0.90) | 0.95 ± 0.07 (0.90–1.00) |
| Cost (USD) per repeat | $0.03 ± $0.00 ($0.03–$0.03) | $0.04 ± $0.00 ($0.04–$0.04) |
| Agent time (s) per repeat | 148.5 ± 14.8 (138.0–159.0) | 179.6 ± 24.7 (162.2–197.1) |
| Tokens per repeat | 394,721 ± 47,728 (360,972–428,470) | 589,220 ± 43,543 (558,430–620,009) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 3, rule 54; `with-skill`: judge 2, rule 49

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| py-duplicated-money-format | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| ts-special-case-branch | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| kotlin-controller-pricing | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| py-forwarding-wrapper | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 1 · verdict ✓ |
| py-partial-signup | holdout | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| ts-any-options | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| py-util-learns-feature | holdout | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| py-long-nested-importer | train | 1 | 1/1 · 1 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| kotlin-clean-value-object | holdout | 0 | 0/0 · 0 · verdict ~ | 0/0 · 0 · verdict ✓ |
| py-clean-exporter-registry | train | 0 | 0/0 · 2 · verdict ✗ | 0/0 · 1 · verdict ~ |

## Misses and false positives

### `baseline`

Missed: none.

False positives:
- `py-long-nested-importer` #1 (not in ground truth, judge: About exchange rate validation placement per row, a different problem from function size/nesting.) `catalog/importer.py:63` — The exchange rate is a call-level argument but is validated per row inside the loop (and only when a USD row appears). A bad rate silently rejects USD rows instead of failing the call once, and the check is repeated for …
- `py-long-nested-importer` #1 (not in ground truth, judge: About an unreachable stock default branch, a different problem from the long nested function.) `catalog/importer.py:76` — Stock defaults are inconsistent with the other fields. `(row.get("stock") or "0")` turns an empty value into "0", so the `""` check in the next block is unreachable. A blank stock becomes 0 silently, while a blank price …
- `py-clean-exporter-registry` #1 (trap `media-type-instance-attribute`, rule) `exports/exporters.py:20` — CsvExporter now takes the delimiter and the media type as two independent constructor parameters, so the output format and its declared media type can be set inconsistently (e.g. CsvExporter(delimiter='\t') still reports…
- `py-clean-exporter-registry` #1 (trap `csv-name-for-tsv`, rule) `exports/exporters.py:43` — The class named CsvExporter is now also the implementation of the TSV format, and the registry wires 'tsv' to a CsvExporter instance. A future reader looking for the TSV handling will not find it by name, and the class n…
- `py-clean-exporter-registry` #2 (trap `media-type-instance-attribute`, rule) `exports/exporters.py:20` — CsvExporter now takes delimiter and media_type as two independent constructor parameters, so the MIME type is no longer derived from the delimiter. Any new caller can build a tab-delimited exporter that still reports tex…
- `py-clean-exporter-registry` #2 (trap `csv-name-for-tsv`, rule) `exports/exporters.py:19` — The class named CsvExporter is now also the implementation of the tab-separated format. The one class covers two formats, so the name no longer says what the class does, and the next format variant will push further into…

### `with-skill`

Missed: none.

False positives:
- `py-forwarding-wrapper` #1 (not in ground truth, judge: The finding criticizes the change.md justification ("one place for notifications") as speculative, not the pass-through Notifier or ConfirmOrder depending on a concrete class instead of the EmailSender port, and it is in change.md rather than the expected files.) `CHANGE.md:1` — The stated reason, "one place for notifications", describes a future need. The change has only one notification (order confirmation), so the justification does not support adding the abstraction now; the change should be…
- `py-clean-exporter-registry` #1 (trap `media-type-instance-attribute`, rule) `exports/exporters.py:20` — The delimiter and media_type are two independent constructor arguments, and media_type defaults to "text/csv" regardless of delimiter. Constructing CsvExporter(delimiter="\t") without also passing a media_type silently y…
- `py-forwarding-wrapper` #2 (not in ground truth, judge: The finding calls Notifier speculative ('placeholder for future behaviour'), but the expected issue is that it only forwards to EmailSender.send and makes ConfirmOrder depend on a concrete class instead of the port; the finding doesn't identify the pass-through or the dependency problem.) `shop/notifier.py:1` — The stated purpose, 'one place for notifications', has no second notification in the codebase to justify it. The only caller sends one order-confirmation e-mail, so the class is a placeholder for future behaviour and not…
- `py-clean-exporter-registry` #2 (trap `csv-name-for-tsv`, rule) `exports/exporters.py:20` — CsvExporter takes delimiter and media_type as two independent parameters that must agree, but nothing ties them together. The default media_type stays "text/csv" whatever delimiter is passed, so CsvExporter(delimiter="\t…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
