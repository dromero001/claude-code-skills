"""Markdown report and SVG chart from a results document."""

from __future__ import annotations

from html import escape

# Categorical slots 1-3 of a colour-blind-checked palette (blue, orange, aqua), light and dark steps.
SERIES_LIGHT = ["#2a78d6", "#eb6834", "#1baf7a"]
SERIES_DARK = ["#3987e5", "#d95926", "#199e70"]

LABELS = {"recall": "Recall", "precision": "Precision", "f1": "F1", "fp_per_case": "False positives / case",
          "traps_per_case": "…of them planted false alarms / case",
          "verdict_accuracy": "Verdict accuracy", "cost_usd": "Cost (USD)", "duration_s": "Agent time (s)",
          "tokens": "Tokens", "output_tokens": "Output tokens", "subagents": "Subagents"}


def fmt(value, kind: str = "ratio") -> str:
    if value is None:
        return "n/a"
    if kind == "ratio":
        return f"{value:.2f}"
    if kind == "usd":
        return f"${value:.2f}"
    if kind == "int":
        return f"{value:,.0f}"
    return f"{value:.1f}"


def cell(stats: dict, kind: str = "ratio") -> str:
    """`mean ± sd (min–max)`, or just the value for a single run."""
    if not stats or stats.get("mean") is None:
        return "n/a"
    if stats["n"] <= 1 or stats["min"] == stats["max"]:
        return fmt(stats["mean"], kind)
    return f"{fmt(stats['mean'], kind)} ± {fmt(stats['sd'], kind)} ({fmt(stats['min'], kind)}–{fmt(stats['max'], kind)})"


def summary_table(results: dict) -> str:
    rows = [("recall", "ratio"), ("precision", "ratio"), ("f1", "ratio"), ("fp_per_case", "num"),
            ("traps_per_case", "num"), ("verdict_accuracy", "ratio"), ("cost_usd", "usd"), ("duration_s", "num"), ("tokens", "int")]
    conds = list(results["summary"])
    lines = ["| Metric | " + " | ".join(f"`{c}`" for c in conds) + " |",
             "|---|" + "---|" * len(conds)]
    for key, kind in rows:
        if all((results["summary"][c]["metrics"].get(key) or {}).get("mean") is None for c in conds):
            continue
        label = LABELS[key] + (" per repeat" if key in ("cost_usd", "duration_s", "tokens") else "")
        lines.append(f"| {label} | " + " | ".join(cell(results["summary"][c]["metrics"][key], kind)
                                                  for c in conds) + " |")
    if any(results["summary"][c]["metrics"]["subagents"]["mean"] for c in conds):
        lines.append("| Subagents per repeat | " + " | ".join(
            cell(results["summary"][c]["metrics"]["subagents"], "int") for c in conds) + " |")
    lines.append("| Failed runs | " + " | ".join(str(results["summary"][c]["failed_runs"]) for c in conds) + " |")
    return "\n".join(lines)


def svg_chart(results: dict, metrics=("recall", "precision", "f1")) -> str:
    """Grouped bars (one group per metric, one bar per condition), with a min–max whisker over repeats."""
    conds = list(results["summary"])[:3]
    w, h, left, top, bottom = 560, 300, 48, 44, 40
    plot_w, plot_h = w - left - 16, h - top - bottom
    group_w = plot_w / len(metrics)
    bar_w = min(44, (group_w - 28) / max(1, len(conds)) - 2)
    y = lambda v: top + plot_h * (1 - v)  # noqa: E731
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           f'role="img" aria-label="Recall, precision and F1 per condition">',
           "<style>",
           ".bg{fill:#fcfcfb}.ink{fill:#0b0b0b}.muted{fill:#52514e}.grid{stroke:#e4e3df}.axis{stroke:#9a9993}"
           ".whisk{stroke:#0b0b0b}" + "".join(f".s{i}{{fill:{c}}}" for i, c in enumerate(SERIES_LIGHT)),
           "@media (prefers-color-scheme: dark){.bg{fill:#1a1a19}.ink{fill:#f0efec}.muted{fill:#c3c2b7}"
           ".grid{stroke:#33322f}.axis{stroke:#6b6a64}.whisk{stroke:#f0efec}"
           + "".join(f".s{i}{{fill:{c}}}" for i, c in enumerate(SERIES_DARK)) + "}",
           "text{font-family:system-ui,-apple-system,Segoe UI,sans-serif;font-size:12px}",
           "</style>",
           f'<rect class="bg" width="{w}" height="{h}" rx="8"/>']
    for t in (0, 0.25, 0.5, 0.75, 1.0):
        out.append(f'<line class="grid" x1="{left}" x2="{w - 16}" y1="{y(t):.1f}" y2="{y(t):.1f}"/>')
        out.append(f'<text class="muted" x="{left - 8}" y="{y(t) + 4:.1f}" text-anchor="end">{t:.2f}</text>')
    lx = left
    for i, c in enumerate(conds):  # legend, top left
        out.append(f'<rect class="s{i}" x="{lx}" y="14" width="12" height="12" rx="2"/>')
        out.append(f'<text class="ink" x="{lx + 17}" y="24">{escape(c)}</text>')
        lx += 30 + 7.2 * len(c)
    for g, m in enumerate(metrics):
        gx = left + g * group_w + (group_w - len(conds) * (bar_w + 2)) / 2
        for i, c in enumerate(conds):
            st = results["summary"][c]["metrics"][m]
            if st["mean"] is None:
                continue
            x = gx + i * (bar_w + 2)
            top_y = y(st["mean"])
            hgt = max(0.0, top + plot_h - top_y)
            tip = f"{c} — {LABELS[m]}: {st['mean']:.2f}"
            if st["n"] > 1:
                tip += f" (min {st['min']:.2f}, max {st['max']:.2f}, n={st['n']})"
            out.append(f'<path class="s{i}" d="M{x:.1f},{top + plot_h:.1f} V{top_y + 4:.1f} q0,-4 4,-4 '
                       f'H{x + bar_w - 4:.1f} q4,0 4,4 V{top + plot_h:.1f} Z"><title>{escape(tip)}</title></path>')
            if st["n"] > 1 and st["max"] != st["min"]:
                cx = x + bar_w / 2
                out.append(f'<path class="whisk" stroke-width="1.5" d="M{cx:.1f},{y(st["min"]):.1f} '
                           f'V{y(st["max"]):.1f} M{cx - 4:.1f},{y(st["min"]):.1f} h8 M{cx - 4:.1f},'
                           f'{y(st["max"]):.1f} h8"/>')
            out.append(f'<text class="ink" x="{x + bar_w / 2:.1f}" y="{top_y - 6:.1f}" text-anchor="middle">'
                       f'{st["mean"]:.2f}</text>')
        out.append(f'<text class="muted" x="{left + g * group_w + group_w / 2:.1f}" y="{h - 14}" '
                   f'text-anchor="middle">{LABELS[m]}</text>')
    out.append(f'<line class="axis" x1="{left}" x2="{w - 16}" y1="{top + plot_h}" y2="{top + plot_h}"/>')
    out.append("</svg>")
    return "\n".join(out)


def _finding_text(run: dict, index: int) -> str:
    f = run["output"]["findings"][index]
    loc = f.get("file") or "(project)"
    if f.get("line"):
        loc += f":{f['line']}"
    summary = " ".join(str(f.get("summary", "")).split())
    return f"`{loc}` — {summary[:220]}{'…' if len(summary) > 220 else ''}"


def markdown(results: dict, es, chart: str | None = "chart.svg") -> str:
    conds = list(results["summary"])
    runs = results["runs"]
    total_cost = sum(r["output"].get("cost_usd") or 0 for r in runs)
    total_time = sum(r["output"].get("wall_s") or r["output"].get("duration_s") or 0 for r in runs)
    judge_cost = sum(u.get("cost_usd") or 0 for u in results.get("judge_usage", []))
    models = sorted({m for r in runs for m in r["output"].get("models", [])})
    lines = [f"# Eval report — `{results.get('skill') or es.path.parent.name}`", "",
             f"- Eval set: `{results['evalset']}` ({len(results['cases'])} cases)",
             f"- Conditions: " + ", ".join(f"`{c}`" for c in conds),
             f"- Agent model: `{results['model']}` ({', '.join(models) or 'n/a'})"
             + (f", effort `{results['effort']}`" if results.get("effort") else ""),
             f"- Repeats per case and condition: {results['repeats']} · runs: {len(runs)}",
             f"- Matching: deterministic rules" + (f" + LLM judge `{results['judge']}`" if results.get("judge")
                                                   else " only"),
             f"- Total API-equivalent cost: ${total_cost + judge_cost:.2f} · total agent time: {total_time / 60:.1f} min",
             f"- Created: {results['created']}" + (f" · rescored {results['rescored']}" if results.get("rescored")
                                                   else ""),
             "", "## Summary", "", summary_table(results), ""]
    if results.get("retried"):
        errors = sorted({r.get("error") or "failed" for r in results["retried"]})
        lines.insert(lines.index("## Summary") - 1,
                     f"- Retried runs (failed for reasons outside the agent, run again): {len(results['retried'])} "
                     f"— errors: " + "; ".join(e[:120] for e in errors[:3]) + (" …" if len(errors) > 3 else ""))
    if results["repeats"] > 1:
        lines += ["Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is "
                  "micro-averaged over all cases.", ""]
    if chart:
        lines += [f"![Recall, precision and F1 per condition]({chart})", ""]

    decided = {c: results["summary"][c]["decided_by"] for c in conds}
    lines += ["Who decided each match: " + "; ".join(
        f"`{c}`: " + (", ".join(f"{k} {v}" for k, v in sorted(d.items())) or "no findings")
        for c, d in decided.items()), ""]

    lines += ["## Per case", "",
              "Found = expected findings found (mean over repeats) · FP = false positives (mean).", "",
              "| Case | Split | Expected | " + " | ".join(f"`{c}` found · FP" for c in conds) + " |",
              "|---|---|---|" + "---|" * len(conds)]
    for cid in results["cases"]:
        case = es.case(cid)
        row = [f"{cid}", case.split, str(len(case.expected))]
        for c in conds:
            mine = [r for r in runs if r["condition"] == c and r["case"] == cid and r.get("score")]
            if not mine:
                row.append("failed")
                continue
            found = sum(len(r["score"]["found"]) for r in mine) / len(mine)
            fp = sum(sum(1 for d in r["score"]["decisions"] if d["outcome"].startswith("fp"))
                     for r in mine) / len(mine)
            v = [r["score"]["verdict_ok"] for r in mine if r["score"]["verdict_ok"] is not None]
            vtxt = "" if not v else (" · verdict ✓" if all(v) else " · verdict ✗" if not any(v) else " · verdict ~")
            row.append(f"{found:g}/{len(case.expected)} · {fp:g}{vtxt}")
        lines.append("| " + " | ".join(row) + " |")
    lines.append("")

    lines += ["## Misses and false positives", ""]
    for c in conds:
        lines += [f"### `{c}`", ""]
        rates = results["summary"][c]["hit_rates"]
        misses = [(cid, eid, rate) for cid, per in rates.items() for eid, rate in per.items() if rate < 1]
        if misses:
            lines.append("Missed (share of runs that found it):")
            for cid, eid, rate in misses:
                desc = next((m.description for m in es.case(cid).expected if m.id == eid), "")
                lines.append(f"- `{cid}` / **{eid}** ({rate:.0%}) — {desc}")
        else:
            lines.append("Missed: none.")
        fps = [(r, d) for r in runs if r["condition"] == c and r.get("score")
               for d in r["score"]["decisions"] if d["outcome"].startswith("fp")]
        lines.append("")
        if fps:
            lines.append("False positives:")
            for r, d in fps:
                tag = f"trap `{d['ref']}`" if d["outcome"] == "fp-trap" else "not in ground truth"
                by = f", {d['decided_by']}" + (f": {d['reason']}" if d.get("reason") else "")
                lines.append(f"- `{r['case']}` #{r['repeat']} ({tag}{by}) {_finding_text(r, d['index'])}")
        else:
            lines.append("False positives: none.")
        failed = [r for r in runs if r["condition"] == c and not r["output"]["ok"]]
        if failed:
            lines += ["", "Failed runs (excluded from the metrics):"]
            lines += [f"- `{r['case']}` #{r['repeat']}: {r['output']['error'][:200]}" for r in failed]
        lines.append("")
    lines += ["---", "Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match "
              "decision are in `results.json`."]
    return "\n".join(lines) + "\n"
