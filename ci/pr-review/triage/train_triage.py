#!/usr/bin/env python3
"""Train and evaluate the finding-triage model: L2-regularised logistic regression over the checklist booleans.

Standard library only.

    python train_triage.py [--dataset dataset.jsonl] [--results results.md] [--model-out ../triage-model.json]

Every number in results.md comes from cases the model did not see: the folds split by case (all findings of a
case on the same side, so rephrasings of one finding never sit on both sides), stratified so every fold has
real findings and false alarms, repeated with several seeds. Inside each training part, a second split by case
chooses the regularisation and the threshold; the test part is touched once.

The threshold rule is the goal of triage: fold away false alarms without losing real bugs, so it is the
highest threshold that still keeps `--target-recall` of the real findings in the training part's out-of-fold
predictions. The model's own `confidence` gets the same rule, as the baseline it has to beat; keeping every
finding is the other baseline. The model is written only if it beats both on held-out cases.
"""
import argparse
import collections
import json
import math
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import pr_review  # noqa: E402

LAMBDAS = [0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0]


# ------------------------------------------------------------------------------------------------------- data

def load_dataset(path, features):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            rows.append({"x": [1.0 if r["features"][n] else 0.0 for n in features], "y": int(r["label"]),
                         "w": float(r.get("weight", 1.0)), "case": r["set"] + "/" + r["case"], "set": r["set"],
                         "confidence": float(r["confidence"]), "decided_by": r.get("decided_by", ""),
                         "id": r.get("id", "")})
    return rows


# ------------------------------------------------------------------------------------------------------- model

def sigmoid(z):
    return pr_review.sigmoid(z)


def predict(beta, bias, x):
    return sigmoid(bias + sum(b * v for b, v in zip(beta, x)))


def solve(a, b):
    """Gaussian elimination with partial pivoting; a is n x n, b has n entries."""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-15:
            raise ValueError("singular system")
        m[col], m[piv] = m[piv], m[col]
        for r in range(col + 1, n):
            f = m[r][col] / m[col][col]
            if f:
                for c in range(col, n + 1):
                    m[r][c] -= f * m[col][c]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (m[r][n] - sum(m[r][c] * x[c] for c in range(r + 1, n))) / m[r][r]
    return x


def fit(rows, lam, iters=50, tol=1e-10):
    """Minimise  sum_i w_i * logloss_i / sum_i w_i  +  lam/2 * |beta|^2  (the bias is not penalised) by
    Newton's method. Returns (beta, bias)."""
    d = len(rows[0]["x"])
    theta = [0.0] * (d + 1)  # bias first
    total = sum(r["w"] for r in rows)
    for _ in range(iters):
        grad = [0.0] * (d + 1)
        hess = [[0.0] * (d + 1) for _ in range(d + 1)]
        for r in rows:
            z = [1.0] + r["x"]
            p = sigmoid(sum(t * v for t, v in zip(theta, z)))
            g, h = r["w"] * (p - r["y"]) / total, r["w"] * p * (1 - p) / total
            for i in range(d + 1):
                if z[i]:
                    grad[i] += g * z[i]
                    for j in range(d + 1):
                        if z[j]:
                            hess[i][j] += h * z[i] * z[j]
        for i in range(1, d + 1):
            grad[i] += lam * theta[i]
            hess[i][i] += lam
        hess[0][0] += 1e-9  # a fold where every row is one class still has a (tiny) curvature for the bias
        step = solve(hess, grad)
        theta = [t - s for t, s in zip(theta, step)]
        if max(abs(s) for s in step) < tol:
            break
    return theta[1:], theta[0]


def log_loss(rows, probs):
    eps = 1e-12
    total = sum(r["w"] for r in rows)
    return -sum(r["w"] * (r["y"] * math.log(max(p, eps)) + (1 - r["y"]) * math.log(max(1 - p, eps)))
                for r, p in zip(rows, probs)) / total


# ------------------------------------------------------------------------------------------------------- folds

def group_folds(rows, k, seed):
    """Split the cases into k folds: cases in random order (by seed), the ones with most false alarms first, each
    to the fold with the fewest false alarms so far (ties: fewest findings). Returns a list of k sets of cases."""
    stats = {}
    for r in rows:
        s = stats.setdefault(r["case"], [0, 0])
        s[r["y"]] += 1
    cases = sorted(stats)
    random.Random(seed).shuffle(cases)
    cases.sort(key=lambda c: (-stats[c][0], -stats[c][1]))
    folds = [set() for _ in range(k)]
    load = [[0, 0] for _ in range(k)]
    for c in cases:
        i = min(range(k), key=lambda j: (load[j][0], load[j][0] + load[j][1], j))
        folds[i].add(c)
        load[i][0] += stats[c][0]
        load[i][1] += stats[c][1]
    return folds


def split(rows, fold):
    return [r for r in rows if r["case"] not in fold], [r for r in rows if r["case"] in fold]


def out_of_fold(rows, k, seed, lam):
    """Out-of-fold probabilities for every row (in row order) at a fixed lambda."""
    probs = {}
    for fold in group_folds(rows, k, seed):
        train, test = split(rows, fold)
        if not test or not train:
            continue
        beta, bias = fit(train, lam)
        for r in test:
            probs[id(r)] = predict(beta, bias, r["x"])
    return [probs[id(r)] for r in rows]


def choose_lambda(rows, k, seed, lambdas=LAMBDAS):
    """The lambda with the lowest out-of-fold weighted log-loss, by case folds inside `rows` only."""
    best = None
    for lam in lambdas:
        loss = log_loss(rows, out_of_fold(rows, k, seed, lam))
        if best is None or loss < best[1] - 1e-12:
            best = (lam, loss)
    return best[0]


def threshold_for_recall(scores, rows, target):
    """The highest threshold t such that keeping score >= t keeps at least `target` of the real findings'
    weight. Thresholds are midpoints between distinct scores, so a tie never splits."""
    pos = sorted(((s, r["w"]) for s, r in zip(scores, rows) if r["y"] == 1), reverse=True)
    total = sum(w for _, w in pos)
    if not total:
        return 0.0
    kept, i = 0.0, 0
    distinct = sorted(set(scores), reverse=True)
    for j, s in enumerate(distinct):
        while i < len(pos) and pos[i][0] >= s:
            kept += pos[i][1]
            i += 1
        if kept >= target * total - 1e-12:
            lower = distinct[j + 1] if j + 1 < len(distinct) else 0.0
            return (s + lower) / 2
    return 0.0


# ------------------------------------------------------------------------------------------------------- metrics

def kept_metrics(rows, keep):
    """Weighted precision, recall and F1 of the kept findings, plus the share of false alarms folded away."""
    tp = sum(r["w"] for r, k in zip(rows, keep) if k and r["y"] == 1)
    fp = sum(r["w"] for r, k in zip(rows, keep) if k and r["y"] == 0)
    pos = sum(r["w"] for r in rows if r["y"] == 1)
    neg = sum(r["w"] for r in rows if r["y"] == 0)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / pos if pos else None
    f1 = (0.0 if not precision and not recall else 2 * precision * recall / (precision + recall)) \
        if precision is not None and recall is not None else None
    return {"precision": precision, "recall": recall, "f1": f1,
            "false_alarms_removed": (neg - fp) / neg if neg else None,
            "kept_share": sum(r["w"] for r, k in zip(rows, keep) if k) / sum(r["w"] for r in rows)}


def brier(rows, probs):
    total = sum(r["w"] for r in rows)
    return sum(r["w"] * (p - r["y"]) ** 2 for r, p in zip(rows, probs)) / total


def auc(rows, scores):
    """Weighted ROC AUC (probability a real finding outscores a false alarm; ties count half)."""
    pos = [(s, r["w"]) for s, r in zip(scores, rows) if r["y"] == 1]
    neg = [(s, r["w"]) for s, r in zip(scores, rows) if r["y"] == 0]
    if not pos or not neg:
        return None
    num = sum(wp * wn * (1.0 if sp > sn else 0.5 if sp == sn else 0.0) for sp, wp in pos for sn, wn in neg)
    return num / (sum(w for _, w in pos) * sum(w for _, w in neg))


def reliability(rows, probs, bins=5):
    out = []
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        sel = [(r, p) for r, p in zip(rows, probs) if lo <= p < hi or (b == bins - 1 and p == 1.0)]
        w = sum(r["w"] for r, _ in sel)
        out.append({"bin": "%.1f-%.1f" % (lo, hi), "n": len(sel), "weight": w,
                    "mean_p": sum(r["w"] * p for r, p in sel) / w if w else None,
                    "observed": sum(r["w"] * r["y"] for r, _ in sel) / w if w else None})
    return out


def summary(values):
    xs = [v for v in values if v is not None]
    if not xs:
        return {"mean": None, "sd": None, "n": 0}
    return {"mean": statistics.fmean(xs), "sd": statistics.stdev(xs) if len(xs) > 1 else 0.0, "n": len(xs)}


# ------------------------------------------------------------------------------------------------------- evaluation

def evaluate(rows, k=5, inner_k=4, seeds=(1, 2, 3, 4, 5), target_recall=0.95, lambdas=LAMBDAS):
    """Repeated grouped k-fold. Per test fold: the model, `confidence` with a threshold chosen the same way, and
    keeping everything. Returns per-fold records and the pooled out-of-fold predictions of the first seed."""
    folds_out, pooled = [], {}
    for seed in seeds:
        for fi, fold in enumerate(group_folds(rows, k, seed)):
            train, test = split(rows, fold)
            if not test or not any(r["y"] == 0 for r in test) or not any(r["y"] == 1 for r in test):
                continue
            lam = choose_lambda(train, inner_k, seed, lambdas)
            beta, bias = fit(train, lam)
            oof = out_of_fold(train, inner_k, seed, lam)
            t_model = threshold_for_recall(oof, train, target_recall)
            t_conf = threshold_for_recall([r["confidence"] for r in train], train, target_recall)
            p_test = [predict(beta, bias, r["x"]) for r in test]
            rec = {"seed": seed, "fold": fi, "lambda": lam, "threshold": t_model, "conf_threshold": t_conf,
                   "n_test": len(test), "cases_test": len(fold),
                   "model": kept_metrics(test, [p >= t_model for p in p_test]),
                   "confidence": kept_metrics(test, [r["confidence"] >= t_conf for r in test]),
                   "keep_all": kept_metrics(test, [True] * len(test)),
                   "brier_model": brier(test, p_test),
                   "brier_confidence": brier(test, [r["confidence"] for r in test]),
                   "brier_base_rate": brier(test, [_base_rate(train)] * len(test)),
                   "auc_model": auc(test, p_test), "auc_confidence": auc(test, [r["confidence"] for r in test])}
            folds_out.append(rec)
            if seed == seeds[0]:
                for r, p in zip(test, p_test):
                    pooled[id(r)] = (p, t_model)
    return folds_out, pooled


def _base_rate(rows):
    return sum(r["w"] * r["y"] for r in rows) / sum(r["w"] for r in rows)


def verdict(folds, share=0.7):
    """Enabled only if, on held-out folds, the model's F1 beats both baselines on average and in at least
    `share` of the folds, and its Brier score beats the model's own confidence."""
    def wins(a, b):
        diffs = [f[a]["f1"] - f[b]["f1"] for f in folds if f[a]["f1"] is not None and f[b]["f1"] is not None]
        return diffs and statistics.fmean(diffs) > 0 and sum(d > 0 for d in diffs) >= share * len(diffs), diffs
    ok_all, d_all = wins("model", "keep_all")
    ok_conf, d_conf = wins("model", "confidence")
    ok_brier = statistics.fmean(f["brier_model"] for f in folds) < statistics.fmean(
        f["brier_confidence"] for f in folds)
    return {"enable": bool(ok_all and ok_conf and ok_brier), "beats_keep_all": bool(ok_all),
            "beats_confidence": bool(ok_conf), "brier_beats_confidence": bool(ok_brier),
            "delta_f1_keep_all": summary(d_all), "delta_f1_confidence": summary(d_conf),
            "folds_won_keep_all": sum(d > 0 for d in d_all), "folds_won_confidence": sum(d > 0 for d in d_conf),
            "folds": len(folds)}


# ------------------------------------------------------------------------------------------------------- report

def fmt(s, digits=2):
    if s["mean"] is None:
        return "n/a"
    return "%.*f ± %.*f" % (digits, s["mean"], digits, s["sd"])


def describe_weight(name, w):
    direction = "raises" if w > 0 else "lowers"
    return "%s: %+.2f (odds × %.2f) — a yes %s the probability that the finding is real" % (
        name, w, math.exp(w), direction)


def report(rows, features, folds, pooled, final, verdict_, args, sensitivity=None):
    pos = [r for r in rows if r["y"] == 1]
    neg = [r for r in rows if r["y"] == 0]
    cases = sorted({r["case"] for r in rows})
    lines = ["# Finding-triage model: evaluation", "",
             "Generated by `train_triage.py` from `dataset.jsonl` (%d findings, %d cases). Features: the checklist v%d "
             "answers of `%s` (the model the CI uses), asked with the CI's prompt about findings that Claude "
             "reviewers reported on the skill-eval cases; labels from the evals' ground truth." % (
                 len(rows), len(cases), args.checklist_version, args.model_name), "",
             "## Data", "",
             "| | Findings | Weighted | Cases |", "|---|---|---|---|",
             "| Real (expected finding) | %d | %.1f | %d |" % (len(pos), sum(r["w"] for r in pos),
                                                              len({r["case"] for r in pos})),
             "| False alarm (planted non-issue or unexpected) | %d | %.1f | %d |" % (
                 len(neg), sum(r["w"] for r in neg), len({r["case"] for r in neg})), "",
             "Real findings are rephrasings of few planted bugs, so at most %d per bug were asked about; each carries "
             "the weight `rephrasings of its bug / kept`, and every metric below is weighted, so it describes all "
             "the unique findings. Neutral findings (debatable or out of scope) are left out." % args.per_item_cap,
             "", "Per eval set:", "", "| Set | Real | False alarm |", "|---|---|---|"]
    for s in sorted({r["set"] for r in rows}):
        lines.append("| %s | %d | %d |" % (s, sum(1 for r in pos if r["set"] == s),
                                          sum(1 for r in neg if r["set"] == s)))
    lines += ["", "Answer rate per feature (share of yes):", "", "| Feature | Real | False alarm |", "|---|---|---|"]
    for i, n in enumerate(features):
        lines.append("| `%s` | %.2f | %.2f |" % (n, _share(pos, i), _share(neg, i)))
    lines += ["", "## Held-out evaluation", "",
              "%d-fold split by case, stratified (every test fold has real findings and false alarms), repeated with "
              "%d seeds: %d test folds. Inside each training part a %d-fold split by case picks lambda (lowest "
              "log-loss) and the threshold (highest that keeps %.0f%% of the real findings out-of-fold). Mean ± "
              "standard deviation over the test folds." % (args.k, len(args.seeds), len(folds), args.inner_k,
                                                            100 * args.target_recall), "",
              "| Kept findings | Precision | Recall | F1 | False alarms removed | Findings kept |",
              "|---|---|---|---|---|---|"]
    for key, label in (("keep_all", "(a) keep everything"), ("confidence", "(b) model `confidence` ≥ threshold"),
                       ("model", "triage model p ≥ threshold")):
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            label, *[fmt(summary([f[key][m] for f in folds])) for m in
                     ("precision", "recall", "f1", "false_alarms_removed", "kept_share")]))
    lines += ["", "| Score | Brier (lower is better) | ROC AUC |", "|---|---|---|",
              "| base rate of the training part | %s | 0.50 |" % fmt(summary([f["brier_base_rate"] for f in folds]), 3),
              "| model `confidence` | %s | %s |" % (fmt(summary([f["brier_confidence"] for f in folds]), 3),
                                                    fmt(summary([f["auc_confidence"] for f in folds]))),
              "| triage model p | %s | %s |" % (fmt(summary([f["brier_model"] for f in folds]), 3),
                                               fmt(summary([f["auc_model"] for f in folds]))),
              "", "Lambda chosen in the %d training parts: %s. Threshold: %s." % (
                  len(folds), ", ".join("%g (%d)" % (lam, n) for lam, n in sorted(
                      collections.Counter(f["lambda"] for f in folds).items())),
                  fmt(summary([f["threshold"] for f in folds]))),
              "", "### Reliability (pooled out-of-fold predictions, seed %d)" % args.seeds[0], "",
              "| p bin | Findings | Mean p | Observed share real |", "|---|---|---|---|"]
    pooled_rows = [r for r in rows if id(r) in pooled]
    probs = [pooled[id(r)][0] for r in pooled_rows]
    for b in reliability(pooled_rows, probs):
        lines.append("| %s | %d | %s | %s |" % (b["bin"], b["n"], _f(b["mean_p"]), _f(b["observed"])))
    if sensitivity:
        lines += ["", "### Sensitivity: without labels nobody decided", "",
                  "%d false alarms are labelled only by default (no rule matched and no judge was asked); "
                  "some may be real problems the ground truth does not list. Without them:" % sensitivity["dropped"],
                  "", "| Kept findings | F1 | False alarms removed | Recall |", "|---|---|---|---|"]
        for key, label in (("keep_all", "(a) keep everything"), ("confidence", "(b) `confidence`"),
                           ("model", "triage model")):
            sf = sensitivity["folds"]
            lines.append("| %s | %s | %s | %s |" % (label, fmt(summary([f[key]["f1"] for f in sf])),
                                                    fmt(summary([f[key]["false_alarms_removed"] for f in sf])),
                                                    fmt(summary([f[key]["recall"] for f in sf]))))
    beta, bias, lam, threshold = final
    lines += ["", "## Weights (trained on all the data)", "",
              "Lambda %g (by case-split cross-validation on all the data), bias %+.2f, threshold %.3f." % (
                  lam, bias, threshold), "", "| Feature | Weight | Odds ratio |", "|---|---|---|"]
    for n, w in sorted(zip(features, beta), key=lambda t: -abs(t[1])):
        lines.append("| `%s` | %+.2f | %.2f |" % (n, w, math.exp(w)))
    lines += ["", "Reading:", ""] + ["- " + describe_weight(n, w) for n, w in
                                     sorted(zip(features, beta), key=lambda t: -abs(t[1]))]
    v = verdict_
    lines += ["", "## Verdict", "",
              "F1 difference, model minus (a) keep everything: %s, better in %d of %d folds. Model minus (b) "
              "confidence: %s, better in %d of %d folds. Brier better than confidence: %s." % (
                  fmt(v["delta_f1_keep_all"], 3), v["folds_won_keep_all"], v["folds"],
                  fmt(v["delta_f1_confidence"], 3), v["folds_won_confidence"], v["folds"],
                  "yes" if v["brier_beats_confidence"] else "no"), "",
              ("**Enabled**: `triage-model.json` is written." if v["enable"] else
               "**Not enabled**: the model does not beat both baselines on held-out cases, so no "
               "`triage-model.json` is shipped."), ""]
    return "\n".join(lines)


def _share(rows, i):
    w = sum(r["w"] for r in rows)
    return sum(r["w"] * r["x"][i] for r in rows) / w if w else float("nan")


def _f(v):
    return "–" if v is None else "%.2f" % v


# ------------------------------------------------------------------------------------------------------- main

def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--dataset", default=os.path.join(HERE, "dataset.jsonl"))
    p.add_argument("--results", default=os.path.join(HERE, "results.md"))
    p.add_argument("--model-out", default=os.path.join(HERE, "triage-model.json"))
    p.add_argument("--k", type=int, default=5)
    p.add_argument("--inner-k", type=int, default=4)
    p.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    p.add_argument("--target-recall", type=float, default=0.95)
    p.add_argument("--per-item-cap", type=int, default=4, help="as in extract_features.py (for the report)")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # a log file on Windows is not UTF-8
    checklist = pr_review.load_checklist()
    features = pr_review.feature_names(checklist)
    rows = load_dataset(args.dataset, features)
    with open(args.dataset, encoding="utf-8") as fh:
        first = json.loads(fh.readline())
    args.checklist_version, args.model_name = first["checklist_version"], first["model"]
    if args.checklist_version != checklist["version"]:
        raise SystemExit("dataset is checklist v%s, checklist.json is v%s" % (args.checklist_version,
                                                                             checklist["version"]))
    folds, pooled = evaluate(rows, args.k, args.inner_k, tuple(args.seeds), args.target_recall)
    v = verdict(folds)
    strict = [r for r in rows if not (r["y"] == 0 and r["decided_by"] == "default")]
    sens = None
    if len(strict) < len(rows):
        sens_folds, _ = evaluate(strict, args.k, args.inner_k, tuple(args.seeds), args.target_recall)
        sens = {"dropped": len(rows) - len(strict), "folds": sens_folds}
    lam = choose_lambda(rows, args.inner_k, args.seeds[0])
    beta, bias = fit(rows, lam)
    threshold = threshold_for_recall(out_of_fold(rows, args.inner_k, args.seeds[0], lam), rows, args.target_recall)
    text = report(rows, features, folds, pooled, (beta, bias, lam, threshold), v, args, sens)
    with open(args.results, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    print(text)
    if v["enable"]:
        model = {"checklist_version": checklist["version"],
                 "weights": {n: round(w, 4) for n, w in zip(features, beta)},
                 "bias": round(bias, 4), "threshold": round(threshold, 4),
                 "trained_on": "%d findings of %d skill-eval cases, features by %s; see triage/results.md" % (
                     len(rows), len({r["case"] for r in rows}), args.model_name)}
        with open(args.model_out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(model, fh, indent=2)
            fh.write("\n")
        print("wrote " + args.model_out)
    elif os.path.exists(args.model_out):
        print("not enabled; %s left untouched" % args.model_out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
