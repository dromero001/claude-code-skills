#!/usr/bin/env python3
"""Feature extraction for the finding-triage model: the production reviewer answers the checklist for every
labelled finding of the skill evals.

Standard library only. The labelled findings come from skills/skill-evals/results/**/results.json (findings
of Claude reviewers on the eval cases, each matched to the ground truth). The features must come from the
model the CI uses, with the CI's own prompt, because a triage model learned on another model's answers would
not transfer. So every request reuses pr_review.py: its system prompt (the checklist), its user prompt (the
code rendered as a diff between untrusted-NONCE markers), its strict response schema, its HTTP client and its
validator. The one addition is a short block that lists the candidate findings and asks for one checklist
answer per candidate instead of a fresh review.

Subcommands:

    plan     build the candidates and their labels, print the counts and the request plan
    run      ask the model, resumable: every answer goes to a JSONL cache keyed by a hash; stops on the
             daily quota or a request budget and continues on the next run
    status   what is cached and what is left
    export   write the dataset (features + labels, no key, no prompt text) to dataset.jsonl

Exit codes of `run`: 0 every candidate answered, 3 stopped early (quota, budget; run again later),
1 error. The API key comes from the AI_API_KEY environment variable, as in the CI, or is read at run time from a
Python file (--key-file, --key-variable) by parsing it, never by importing it; it is never printed or written.
"""
import argparse
import ast
import collections
import hashlib
import json
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
EVALS = os.path.join(ROOT, "skills", "skill-evals")
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(EVALS, "scripts"))
import pr_review  # noqa: E402
import evalset  # noqa: E402
import scoring  # noqa: E402

PROMPT_VERSION = "triage-extract-v1"
MODEL = "openai/gpt-oss-safeguard-20b"
BASE_URL = "https://api.groq.com/openai/v1"
# Models other automations of the same Groq organization depend on: never call them from here.
FORBIDDEN_MODELS = {"qwen/qwen3.8-27b", "openai/gpt-oss-20b", "openai/gpt-oss-120b"}
EVAL_SETS = ["hexagonal-check", "structural-review", "adversarial-review", "adversarial-review-hard"]
DEFAULT_CACHE = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "pr-review-triage",
                             "features-cache.jsonl")
DATASET = os.path.join(HERE, "dataset.jsonl")
LABELS = {"tp": 1, "duplicate": 1, "fp-trap": 0, "fp-unexpected": 0}  # out-of-scope: neutral, left out


# ---------------------------------------------------------------------------------------------------- candidates

def norm(text):
    return " ".join(str(text or "").split())


def finding_key(set_name, case_id, f):
    """Same text in another repeat or another results file is the same finding."""
    return "|".join([set_name, case_id, scoring.normalise_path(f.get("file") or ""), norm(f.get("summary")).lower()])


def candidate_id(key):
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def label_finding(case, es, reported, judged):
    """Outcome against the current ground truth: rules first, then a judge decision recorded in any results file
    for this same finding (if it names an item that still exists), else the scorer's default."""
    score = scoring.score_case(case, [reported], out_of_scope=es.out_of_scope)
    d = score.decisions[0]
    if d.decided_by != "default":
        return d.outcome, d.decided_by, d.ref
    expected = {m.id for m in case.expected}
    traps = {m.id for m in case.non_issues}
    for j in judged:
        if j.get("outcome") in ("tp", "duplicate") and j.get("ref") in expected:
            return "tp", "judge", j["ref"]
        if j.get("outcome") == "fp-trap" and j.get("ref") in traps:
            return "fp-trap", "judge", j["ref"]
        if j.get("outcome") == "fp-unexpected":
            return "fp-unexpected", "judge", ""
    return d.outcome, d.decided_by, d.ref


# The sample was fixed on 2026-12-20, before any answer was asked for. Results of the same sets recorded later are
# left out: they would change it halfway (this one, a rejected variant, only added false alarms).
LATER_RESULTS = ("adversarial-review-hard/haiku-latent-candidate/",)


def load_sets():
    return {name: evalset.load(os.path.join(EVALS, "evals", name, "evalset.json")) for name in EVAL_SETS}


def collect_candidates(results_glob=None):
    """One candidate per unique finding text, labelled against the current evalset.json of its set."""
    import glob
    sets = load_sets()
    pattern = results_glob or os.path.join(EVALS, "results", "**", "results.json")
    seen = collections.OrderedDict()
    for path in sorted(glob.glob(pattern, recursive=True)):
        if any(later in path.replace("\\", "/") for later in LATER_RESULTS):
            continue
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        set_name = data["evalset"].replace("\\", "/").split("/")[-2]
        if set_name not in sets:
            continue
        for run in data["runs"]:
            decisions = {d["index"]: d for d in (run.get("score") or {}).get("decisions", [])}
            for i, f in enumerate((run.get("output") or {}).get("findings") or []):
                if not norm(f.get("summary")):
                    continue
                key = finding_key(set_name, run["case"], f)
                entry = seen.setdefault(key, {"set": set_name, "case": run["case"], "finding": f, "judged": [],
                                              "sources": set(), "repeats": 0})
                entry["repeats"] += 1
                entry["sources"].add(os.path.relpath(path, ROOT).replace("\\", "/"))
                d = decisions.get(i)
                if d and d.get("decided_by") == "judge":
                    entry["judged"].append(d)
    out = []
    for key, e in seen.items():
        es = sets[e["set"]]
        case = es.case(e["case"])
        rep = scoring.Reported.from_dict(e["finding"])
        outcome, by, ref = label_finding(case, es, rep, e["judged"])
        f = e["finding"]
        out.append({"id": candidate_id(key), "set": e["set"], "case": e["case"],
                    "file": rep.file, "line": rep.line or 0, "severity_reported": rep.severity,
                    "claim": norm(f.get("summary")), "trigger": norm(f.get("evidence")),
                    "outcome": outcome, "decided_by": by, "ref": ref, "label": LABELS.get(outcome),
                    "repeats": e["repeats"], "sources": sorted(e["sources"])})
    return out, sets


# ---------------------------------------------------------------------------------------------------- rendering

def case_context(es, case):
    """Fixture files, the lines CHANGE.diff adds (None: no CHANGE.diff, the whole project is under review) and
    a PR title taken from CHANGE.md's heading (never the case title, which can give the answer away)."""
    base = case.fixture.get("dir")
    files = {}
    for rel in evalset.fixture_files(es, case):
        if base:
            with open(os.path.join(base, rel), encoding="utf-8", errors="replace") as fh:
                files[rel] = fh.read()
        else:
            files[rel] = case.fixture["files"][rel]
    added = None
    if "CHANGE.diff" in files:
        added = {}
        for fd in pr_review.parse_diff(_as_git_diff(files["CHANGE.diff"])):
            added[fd.path] = ("all" if fd.status == "added" else fd.added_lines)
    title = ""
    if "CHANGE.md" in files:
        first = next((l for l in files["CHANGE.md"].splitlines() if l.strip()), "")
        title = re.sub(r"^#+\s*(Change:\s*)?", "", first).strip()
    return {"files": files, "added": added, "title": title}


def _as_git_diff(text):
    """CHANGE.diff files are plain unified diffs (---/+++ headers); give each file the `diff --git` line
    pr_review.parse_diff expects."""
    out, lines = [], text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("--- ") and i + 1 < len(lines) and lines[i + 1].startswith("+++ "):
            new = lines[i + 1][4:].strip()
            old = line[4:].strip()
            path = new if new != "/dev/null" else old
            path = path[2:] if path[:2] in ("a/", "b/") else path
            out.append("diff --git a/%s b/%s" % (path, path))
            if old == "/dev/null":
                out.append("new file mode 100644")
        out.append(line)
    return "\n".join(out) + "\n"


def resolve_file(ctx, reported_path):
    hits = [p for p in ctx["files"] if scoring.same_file(reported_path, p)]
    if not hits:
        return None
    return min(hits, key=len)


def render_window(ctx, path, lines_of_interest, max_chars):
    """A FileDiff of the lines around the cited ones, rendered exactly as pr_review renders a PR diff:
    lines the change adds get '+', the others are context. The window grows around the cited lines until the
    next line would pass max_chars."""
    text = ctx["files"][path].splitlines()
    n = len(text)
    if n == 0:
        text, n = [""], 1
    added = ctx["added"]
    if added is None:
        marks, status = "all", "added"
    else:
        marks = added.get(path, set())
        status = "added" if marks == "all" else "modified"
    cited = [min(max(1, l), n) for l in lines_of_interest if l] or [1]
    lo, hi = min(cited), max(cited)

    def cost(i):
        return len(text[i - 1]) + 10

    size = sum(cost(i) for i in range(lo, hi + 1))
    while True:
        grew = False
        for cand in (lo - 1, hi + 1):
            if 1 <= cand <= n and size + cost(cand) <= max_chars:
                size += cost(cand)
                lo, hi = (cand, hi) if cand < lo else (lo, cand)
                grew = True
        if not grew:
            break
    body = []
    for i in range(lo, hi + 1):
        is_added = marks == "all" or i in marks
        body.append(("+" if is_added else " ") + text[i - 1])
    header = ["diff --git a/%s b/%s" % (path, path)]
    if status == "added" and lo == 1:
        header.append("new file mode 100644")
    header += ["--- a/%s" % path, "+++ b/%s" % path, "@@ -%d,%d +%d,%d @@" % (lo, hi - lo + 1, lo, hi - lo + 1)]
    fd = pr_review.parse_diff("\n".join(header + body) + "\n")[0]
    fd.path = path
    return fd


CANDIDATE_TEXT_LIMIT = 240


def candidates_block(cands):
    lines = ["Another reviewer already reported the %d candidate finding(s) below about this diff. Do not look "
             "for new problems. Return exactly %d entries in \"findings\", one per candidate, in the same order: "
             "copy its file and line, restate its claim and trigger in one short sentence each, then give your "
             "own severity, answer every checklist question for that candidate and give your confidence that it "
             "is a real defect. Return every candidate, also the ones you think are wrong (with low confidence)."
             % (len(cands), len(cands)), ""]
    for i, c in enumerate(cands, 1):
        lines.append("Candidate %d: file %s, line %d" % (i, c["path"], c["line"]))
        lines.append("  claim: " + c["claim"][:CANDIDATE_TEXT_LIMIT])
        lines.append("  trigger: " + (c["trigger"][:CANDIDATE_TEXT_LIMIT] or "(none given)"))
    return "\n".join(lines)


def build_messages(checklist, fd, cands, title, nonce):
    """Production system prompt and user prompt, plus the candidates block inside the untrusted markers."""
    user = pr_review.user_prompt([fd], nonce, title)
    tag = "untrusted-" + nonce
    block = candidates_block(cands).replace(tag, "untrusted-REDACTED")
    closing = "</%s>" % tag
    user = user.replace(closing, "\n" + block + "\n" + closing, 1)
    user = user.replace("Review the diff above and answer with the JSON object only.",
                        "Answer the checklist for each candidate above and answer with the JSON object only.")
    return [{"role": "system", "content": pr_review.system_prompt(checklist)}, {"role": "user", "content": user}]


def cache_key(model, checklist_version, cand):
    raw = "|".join([PROMPT_VERSION, model, str(checklist_version), cand["id"]])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------------------------------- planning

def plan_requests(cands, contexts, max_batch=2, window_chars=1000, span_lines=30):
    """Groups of candidates that share a file and sit close together; each group becomes one request."""
    by_file = collections.OrderedDict()
    skipped = []
    for c in cands:
        ctx = contexts[(c["set"], c["case"])]
        path = resolve_file(ctx, c["file"])
        if not path:
            skipped.append((c, "file not in the fixture"))
            continue
        c = dict(c, path=path)
        by_file.setdefault((c["set"], c["case"], path), []).append(c)
    groups = []
    for (s, case, path), items in by_file.items():
        items.sort(key=lambda c: (c["line"] or 0, c["id"]))
        cur = []
        for c in items:
            if cur and (len(cur) >= max_batch or (c["line"] or 1) - (cur[0]["line"] or 1) > span_lines):
                groups.append(cur)
                cur = []
            cur.append(c)
        if cur:
            groups.append(cur)
    return order_groups(groups), skipped


def order_groups(groups):
    """False alarms are scarce, so the requests that carry one go first; within each tier the cases take turns,
    so a partial extraction still covers every case."""
    out = []
    for tier in (lambda g: any(c["label"] == 0 for c in g), lambda g: not any(c["label"] == 0 for c in g)):
        per_case = collections.OrderedDict()
        for g in groups:
            if tier(g):
                per_case.setdefault((g[0]["set"], g[0]["case"]), []).append(g)
        queues = list(per_case.values())
        while any(queues):
            for q in queues:
                if q:
                    out.append(q.pop(0))
    return out


def estimate_tokens(messages, n_findings):
    """Measured on the first request: 4.9K characters of prompt were 1,613 prompt tokens (the strict schema in
    response_format adds about 250) and one answered candidate about 260 completion tokens."""
    chars = sum(len(m["content"]) for m in messages)
    return int(chars / 3.6) + 250 + 100 + 200 * n_findings


# ---------------------------------------------------------------------------------------------------- key, cache

def api_key_from(args):
    if args.key_file:
        return read_key(args.key_file, args.key_variable)
    key = os.environ.get("AI_API_KEY", "").strip()
    if not key:
        raise SystemExit("no key: set AI_API_KEY or pass --key-file")
    return key


def read_key(path, variable):
    """Parse the file and return the string assigned to `variable`; never import or execute it."""
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=os.path.basename(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == variable for t in node.targets):
            if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str) and node.value.value:
                return node.value.value.strip()
    raise SystemExit("no string literal %s in %s" % (variable, path))


def load_cache(path):
    out = {}
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        continue  # a line cut by a crash; the candidate is asked again
                    out[rec["key"]] = rec
    return out


def append_cache(path, records):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


# ---------------------------------------------------------------------------------------------------- throttle

class Throttle:
    """Sliding 60-second window of tokens actually used, so a request is sent only when it fits the
    per-minute limit; headers (x-ratelimit-remaining-tokens / -reset-tokens) tighten it when present."""

    def __init__(self, tpm, clock=time.monotonic, sleep=time.sleep):
        self.tpm, self.clock, self.sleep = tpm, clock, sleep
        self.used = collections.deque()
        self.not_before = 0.0

    def wait_for(self, tokens):
        while True:
            now = self.clock()
            while self.used and now - self.used[0][0] >= 60:
                self.used.popleft()
            in_window = sum(t for _, t in self.used)
            wait = max(0.0, self.not_before - now)
            if not wait and in_window + tokens > self.tpm and self.used:
                wait = 60 - (now - self.used[0][0]) + 0.5
            if wait <= 0:
                return
            self.sleep(wait)

    def record(self, tokens, headers=None):
        self.used.append((self.clock(), tokens))
        remaining = _num(headers, "x-ratelimit-remaining-tokens")
        reset = _duration(headers.get("x-ratelimit-reset-tokens") if headers else None)
        if remaining is not None and reset is not None and remaining < self.tpm / 2:
            self.not_before = max(self.not_before, self.clock() + reset + 0.5)


def _num(headers, name):
    try:
        return float(headers.get(name)) if headers else None
    except (TypeError, ValueError):
        return None


def _duration(text):
    """Groq writes durations like '7.66s', '2m59.5s', '1h2m3s' or '120ms'."""
    if not text:
        return None
    total, found = 0.0, False
    for value, unit in re.findall(r"([\d.]+)(ms|h|m|s)", text):
        found = True
        total += float(value) * {"ms": 0.001, "s": 1, "m": 60, "h": 3600}[unit]
    return total if found else None


class HeaderOpener:
    """urlopen that remembers the last response's rate-limit headers (never the request's)."""

    def __init__(self, opener=urllib.request.urlopen):
        self.opener = opener
        self.headers = {}

    def __call__(self, req, timeout=None):
        try:
            resp = self.opener(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            self.headers = {k.lower(): v for k, v in (e.headers or {}).items() if k.lower().startswith("x-ratelimit")
                            or k.lower() == "retry-after"}
            raise
        self.headers = {k.lower(): v for k, v in resp.headers.items() if k.lower().startswith("x-ratelimit")}
        return resp


# ---------------------------------------------------------------------------------------------------- run

def match_answers(found, group):
    """The model returns one entry per candidate, in order. Returns {candidate id: finding} for the entries that
    line up (same count; same file), else {}."""
    if len(found) != len(group):
        return {}
    out = {}
    for f, c in zip(found, group):
        if f["file"] != c["path"]:
            return {}
        out[c["id"]] = f
    return out



def record_for(model, checklist, cand, f, usage, batch_size, window_chars):
    return {"key": cache_key(model, checklist["version"], cand), "candidate": cand["id"], "model": model,
            "checklist_version": checklist["version"], "prompt_version": PROMPT_VERSION,
            "checklist": f["checklist"], "confidence": f["confidence"], "severity": f["severity"],
            "line_echoed": f["line"], "batch_size": batch_size, "window_chars": window_chars, "usage": usage,
            "at": time.strftime("%Y-%m-%dT%H:%M:%S")}


RETRYABLE = ("HTTP 413", "json_validate_failed", "cut off at max-output-tokens")


def fit_request(checklist, ctx, g, window, max_tokens, limit):
    """Render the request and shrink the code window until Groq's own pre-check should pass: it refuses (HTTP
    413) when about a quarter of the characters plus max_tokens exceeds the per-minute limit."""
    while True:
        window = max(200, window)
        fd = render_window(ctx, g[0]["path"], [c["line"] for c in g], window)
        messages = build_messages(checklist, fd, g, ctx["title"], secrets.token_hex(8))
        over = sum(len(m["content"]) for m in messages) / 4 + max_tokens - limit
        if over <= 0 or window <= 200:
            return fd, messages, window
        window -= int(over * 4) + 50


def _failure(model, checklist, cand, reason, batch_size, final=False):
    """A batch that failed is asked again one candidate at a time; a single that failed is given up (a later run
    tries once more if the cause was the size or a cut-off answer, unless `final`)."""
    rec = {"key": cache_key(model, checklist["version"], cand), "candidate": cand["id"], "model": model,
           "checklist_version": checklist["version"], "prompt_version": PROMPT_VERSION, "final": final,
           "error": redact_ids(reason)[:200], "batch_size": batch_size, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    rec["failed_batch" if batch_size > 1 else "gave_up"] = True
    return rec


def redact_ids(text):
    """Provider errors name the organization; keep it out of logs and files."""
    return re.sub(r"org_[0-9A-Za-z]+", "org_***", text or "")


# ---------------------------------------------------------------------------------------------------- sample

def sample(cands, per_item_cap):
    """Every false alarm, and at most per_item_cap real findings per ground-truth item (the evals rephrase the
    same planted bug many times: 432 real findings are 32 items). The pick is deterministic (by candidate id) and
    each kept real finding carries weight = item size / kept, so weighted metrics describe all unique findings."""
    out, groups = [], collections.OrderedDict()
    for c in cands:
        if c["label"] is None:
            continue
        if c["label"] == 1 and per_item_cap:
            groups.setdefault((c["set"], c["case"], c["ref"] or c["file"]), []).append(c)
        else:
            out.append(dict(c, weight=1.0))
    for items in groups.values():
        kept = sorted(items, key=lambda c: c["id"])[:per_item_cap]
        out += [dict(c, weight=len(items) / len(kept)) for c in kept]
    order = {c["id"]: i for i, c in enumerate(cands)}
    return sorted(out, key=lambda c: order[c["id"]])


def prepare(args):
    """All unique findings, the sample to ask about (only findings whose file is in the fixture) and the
    rendered context of every case."""
    cands, sets = collect_candidates()
    contexts = {(c["set"], c["case"]): case_context(sets[c["set"]], sets[c["set"]].case(c["case"])) for c in cands}
    placeable = [c for c in cands if resolve_file(contexts[(c["set"], c["case"])], c["file"])]
    return cands, sample(placeable, args.per_item_cap), contexts


# ---------------------------------------------------------------------------------------------------- run

def run(args, out=print, opener=None, sleep=time.sleep, key=None):
    if args.model in FORBIDDEN_MODELS:
        raise SystemExit("refusing to call %s: other automations depend on its quota" % args.model)
    checklist = pr_review.load_checklist()
    _, chosen, contexts = prepare(args)
    cache = load_cache(args.cache)

    def state(c):
        return cache.get(cache_key(args.model, checklist["version"], c), {})

    def retryable(rec):  # given up before the request was sized to fit, or before the longer answer retry
        return not rec.get("final") and any(k in rec.get("error", "") for k in RETRYABLE)

    todo = [c for c in chosen if "checklist" not in state(c)
            and (not state(c).get("gave_up") or retryable(state(c)))]
    groups, skipped = plan_requests(todo, contexts, args.max_batch, args.window_chars)
    regrouped = []
    for g in groups:  # candidates whose batch went wrong once are asked alone
        if len(g) > 1 and any(state(c).get("failed_batch") for c in g):
            regrouped += [[c] for c in g]
        else:
            regrouped.append(g)
    groups = regrouped
    out("%d candidates in the sample, %d answered, %d to ask in %d request(s); %d skipped"
        % (len(chosen), len(chosen) - len(todo), len(todo), len(groups), len(skipped)))
    if not groups:
        return 0
    api_key = key or api_key_from(args)
    throttle = Throttle(args.tpm, sleep=sleep)
    opener = HeaderOpener(opener or urllib.request.urlopen)
    sent = 0
    for g in groups:
        ctx = contexts[(g[0]["set"], g[0]["case"])]
        max_tokens = args.base_output_tokens + args.output_tokens_per_finding * len(g)
        window = args.window_chars - sum(min(len(c["claim"]), CANDIDATE_TEXT_LIMIT) +
                                         min(len(c["trigger"]), CANDIDATE_TEXT_LIMIT) for c in g[1:])
        content, attempts, longer = None, 0, False
        while True:
            if sent >= args.max_requests:
                out("request budget of this run used (%d); run again to continue" % args.max_requests)
                return 3
            if attempts >= 4:
                append_cache(args.cache, [_failure(args.model, checklist, c, "too large after 4 tries", len(g), True)
                                          for c in g])
                break
            attempts += 1
            fd, messages, window = fit_request(checklist, ctx, g, window, max_tokens, args.request_limit)
            body = pr_review.request_body(args.model, messages, checklist, "json_schema", max_tokens, "low")
            estimate = estimate_tokens(messages, len(g))
            throttle.wait_for(min(estimate, args.tpm))
            sent += 1
            try:
                content, usage = pr_review.chat_completion(args.base_url, api_key, body, max_wait=90,
                                                           opener=opener, sleep=sleep)
                break
            except pr_review.AiError as e:
                text = redact_ids(str(e))
                if e.kind == "quota":
                    out("stopping for today: %s (requests left today: %s)"
                        % (text, opener.headers.get("x-ratelimit-remaining-requests", "?")))
                    return 3
                if e.kind == "auth":
                    out("the provider rejected the key: " + text)
                    return 1
                if "HTTP 413" in text:  # refused before the model ran: no tokens, no daily request used
                    sent -= 1
                    out("too large at %d characters of code; trying %d" % (window, int(window * 0.7)))
                    window = int(window * 0.7)
                    continue
                throttle.record(estimate, opener.headers)
                if e.kind == "bad-response" and not longer and any(k in text for k in RETRYABLE[1:]):
                    longer = True  # the answer ran out of tokens: once more with room for a longer one
                    max_tokens += 200
                    out("answer cut off; once more with %d output tokens" % max_tokens)
                    continue
                if e.kind == "bad-response":
                    out("request for %s failed (%s)" % ([c["id"] for c in g], text[:300]))
                    append_cache(args.cache, [_failure(args.model, checklist, c, text, len(g), longer) for c in g])
                    break
                out("provider unavailable (%s); stopping this run" % text[:160])
                return 3
        if content is None:
            continue
        tokens = int(usage.get("total_tokens") or estimate)
        throttle.record(tokens, opener.headers)
        try:
            found, dropped = pr_review.parse_findings(content, checklist, {fd.path: fd})
        except pr_review.AiError as e:
            found, dropped = [], [str(e)]
        answers = match_answers(found, g)
        if not answers:
            out("answer for %s did not line up (%d entries for %d candidates; dropped: %s)"
                % ([c["id"] for c in g], len(found), len(g), "; ".join(dropped)[:120]))
            append_cache(args.cache, [_failure(args.model, checklist, c, "did not line up", len(g)) for c in g])
            continue
        append_cache(args.cache, [record_for(args.model, checklist, c, answers[c["id"]], usage, len(g), window)
                                  for c in g])
        out("ok %s: %d tokens, requests left today %s" % (",".join(c["id"] for c in g), tokens,
                                                         opener.headers.get("x-ratelimit-remaining-requests", "?")))
        remaining = _num(opener.headers, "x-ratelimit-remaining-requests")
        if remaining is not None and remaining <= args.reserve_requests:
            out("leaving %d request(s) of today's quota for the CI; run again tomorrow" % remaining)
            return 3
    cache = load_cache(args.cache)
    return 0 if all("checklist" in state(c) or state(c).get("gave_up") for c in chosen) else 3


# ---------------------------------------------------------------------------------------------------- report

def status(args, out=print):
    checklist = pr_review.load_checklist()
    cands, chosen, _ = prepare(args)
    cache = load_cache(args.cache)
    recs = [cache.get(cache_key(args.model, checklist["version"], c), {}) for c in chosen]
    answered = sum(1 for r in recs if "checklist" in r)
    gave_up = sum(1 for r in recs if r.get("gave_up"))
    out("unique findings %d (labelled %d, neutral %d); sample %d (real %d, false alarm %d)"
        % (len(cands), sum(c["label"] is not None for c in cands), sum(c["label"] is None for c in cands),
           len(chosen), sum(c["label"] for c in chosen), sum(1 - c["label"] for c in chosen)))
    out("answered %d, given up %d, left %d" % (answered, gave_up, len(chosen) - answered - gave_up))
    return 0 if answered + gave_up == len(chosen) else 3


def plan(args, out=print):
    checklist = pr_review.load_checklist()
    cands, chosen, contexts = prepare(args)
    c = collections.Counter((x["set"], x["outcome"], x["decided_by"]) for x in cands)
    for k in sorted(c):
        out("%-26s %-14s %-8s %4d" % (k + (c[k],)))
    groups, skipped = plan_requests(chosen, contexts, args.max_batch, args.window_chars)
    out("labelled %d, neutral %d; sample %d (real %d, false alarm %d) in %d request(s) at batch %d; %d skipped"
        % (sum(x["label"] is not None for x in cands), sum(x["label"] is None for x in cands), len(chosen),
           sum(x["label"] for x in chosen), sum(1 - x["label"] for x in chosen), len(groups), args.max_batch,
           len(skipped)))
    if args.show:
        g = groups[args.show - 1]
        ctx = contexts[(g[0]["set"], g[0]["case"])]
        fd = render_window(ctx, g[0]["path"], [x["line"] for x in g], args.window_chars)
        msgs = build_messages(checklist, fd, g, ctx["title"], "0" * 16)
        out(msgs[1]["content"])
        out("estimated tokens: %d" % estimate_tokens(msgs, len(g)))
    return 0


def export(args, out=print):
    checklist = pr_review.load_checklist()
    _, chosen, _ = prepare(args)
    cache = load_cache(args.cache)
    rows = []
    for c in chosen:
        rec = cache.get(cache_key(args.model, checklist["version"], c))
        if not rec or "checklist" not in rec:
            continue
        rows.append({"id": c["id"], "set": c["set"], "case": c["case"], "file": c["file"], "line": c["line"],
                     "claim": c["claim"][:200], "outcome": c["outcome"], "decided_by": c["decided_by"],
                     "ref": c["ref"], "label": c["label"], "weight": round(c["weight"], 4), "repeats": c["repeats"],
                     "features": rec["checklist"], "confidence": rec["confidence"], "severity": rec["severity"],
                     "model": rec["model"], "checklist_version": rec["checklist_version"],
                     "prompt_version": rec["prompt_version"]})
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    out("wrote %d rows to %s" % (len(rows), args.out))
    return 0


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("command", choices=["plan", "run", "status", "export"])
    p.add_argument("--cache", default=DEFAULT_CACHE)
    p.add_argument("--key-file", default="", help="a Python file that assigns the key to --key-variable")
    p.add_argument("--key-variable", default="GROQ_API_KEY")
    p.add_argument("--model", default=MODEL)
    p.add_argument("--base-url", default=BASE_URL)
    p.add_argument("--per-item-cap", type=int, default=4,
                   help="real findings kept per ground-truth item (0: all)")
    p.add_argument("--max-batch", type=int, default=1,
                   help="candidates per request; with a 2K tokens-per-minute limit only 1 fits")
    p.add_argument("--window-chars", type=int, default=1000)
    p.add_argument("--base-output-tokens", type=int, default=350)
    p.add_argument("--output-tokens-per-finding", type=int, default=250)
    p.add_argument("--tpm", type=int, default=1900, help="tokens per minute to stay under")
    p.add_argument("--request-limit", type=int, default=1990,
                   help="characters/4 + max_tokens of one request must stay under this (Groq's 413 pre-check)")
    p.add_argument("--max-requests", type=int, default=75, help="requests in this run")
    p.add_argument("--reserve-requests", type=int, default=20,
                   help="stop when the day's remaining requests fall to this (left for the CI)")
    p.add_argument("--show", type=int, default=0, help="plan: print the prompt of request N")
    p.add_argument("--out", default=DATASET)
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    return {"plan": plan, "run": run, "status": status, "export": export}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
