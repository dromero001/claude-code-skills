# PR review in CI: architecture scan + AI review, no Claude account

> 🇪🇸 Resumen en español: [LEEME del repositorio](../../LEEME.md#revisión-automática-de-pull-requests).

A reusable GitHub Actions workflow, [`.github/workflows/pr-review.yml`](../../.github/workflows/pr-review.yml),
that reviews every pull request and keeps **one** comment on it up to date:

1. **Architecture scan** (deterministic, no AI): [`hexagonal-check`](../../skills/hexagonal-check/README.md)'s
   `check_layers.py` with the layer config you pass. Its violations are listed, and fail the job only if you ask.
2. **AI review** (optional): the diff goes to **any OpenAI-compatible Chat Completions endpoint** with a key you
   store as a repository secret. The default is [Groq](https://console.groq.com)'s free plan with
   `openai/gpt-oss-safeguard-20b` and a deliberately small budget (see [Choosing the model](#choosing-the-model)). The model answers JSON; every finding carries a file, a line, a claim, the
   trigger that makes it fail, a severity, a **boolean checklist** and its own confidence.
3. **Triage hook** (optional): a small logistic-regression weights file turns the checklist into a probability per
   finding; findings below its threshold are folded into a collapsed section, never deleted.

It needs no Claude account, no Anthropic key and no paid service: only the workflow's own `GITHUB_TOKEN` and,
for the AI part, a free key from a provider you choose. Python 3 standard library only.

## Use it

Add `.github/workflows/review.yml` to the repository:

```yaml
name: PR review
on:
  pull_request:
permissions: {}
jobs:
  review:
    permissions:
      contents: read
      pull-requests: write
    uses: dromero001/claude-code-skills/.github/workflows/pr-review.yml@<full commit SHA of v2.7.1>  # v2.7.1
    with:
      hexagonal-config: hexagonal.json        # optional: leave out for projects without layers
    secrets:
      ai-api-key: ${{ secrets.GROQ_API_KEY }}  # optional: without it the AI step is skipped with a note
```

To enable the AI part:

1. Create a key at [console.groq.com](https://console.groq.com) → API Keys (free plan; no card needed).
2. In each repository: Settings → Secrets and variables → Actions → New repository secret, name `GROQ_API_KEY`,
   value the key. From a terminal: `gh secret set GROQ_API_KEY --repo <owner>/<repo>` (it prompts for the value,
   which stays out of your shell history).

**One secret for every repository?** Not on a personal account: GitHub Actions has repository, environment and
organization secrets, but no account-wide ones. Organization secrets can be shared with selected repositories,
but on GitHub Free they are **not accessible to private repositories**. So for private repositories of a personal
account, the secret goes into each repository (the `gh secret set` line above, once per repository).

### Inputs

| Input | Default | What it does |
|---|---|---|
| `hexagonal-config` | empty (scan off) | Path of a `check_layers.py` config in the caller repository. |
| `fail-on-violations` | `false` | Fail the job when the scan finds violations. AI findings never fail the job. |
| `ai-review` | `true` | Turn the AI part off without removing the secret. |
| `ai-base-url` | `https://api.groq.com/openai/v1` | OpenAI-compatible base URL; the script calls `<base>/chat/completions`. |
| `ai-model` | `openai/gpt-oss-safeguard-20b` | Model id at that endpoint (see [Choosing the model](#choosing-the-model)). |
| `ai-reasoning-effort` | `low` | Sent as `reasoning_effort` (reasoning models such as gpt-oss); empty to omit. |
| `ai-response-format` | `json_schema` | `json_schema` (strict structured output), `json_object` or `none`. |
| `max-chunk-chars` | `1300` | Diff characters per request. A file bigger than this is listed as not reviewed. |
| `max-requests` | `3` | Requests per run; files beyond them are listed as not reviewed. |
| `max-output-tokens` | `600` | `max_tokens` per request. |
| `time-budget` | `240` | Seconds the AI part may take, waits for rate limits included. |
| `triage-model` | empty | Path of a triage weights file in the caller repository (see below). |

Secret: `ai-api-key` (optional).

### Other providers

Any endpoint that speaks the OpenAI Chat Completions API works: set `ai-base-url`, `ai-model` and pass that
provider's key. If it does not support strict structured outputs, use `ai-response-format: json_object`; if the
model is not a reasoning model and the provider rejects `reasoning_effort`, set `ai-reasoning-effort: ""`.

**Mind where your code goes.** The diff is sent to the provider. Groq says it does not retain inference data by
default ([Your data](https://console.groq.com/docs/your-data)). **Google's Gemini API free tier, on the other
hand, uses submitted content to improve Google's products and lets human reviewers read it**, and its terms ask
you not to send confidential information ([Gemini API terms](https://aistudio.google.com/docs/terms)): do not
point it at private code.

### Choosing the model

Groq's free limits are **per model and per organization**: every key of the same Groq organization draws from the
same daily quota. Model ids and limits change; check `GET <base>/models` and console.groq.com → Settings → Limits
before changing anything. What a free key saw on 20/12/2026 (listed by the models endpoint from a workflow run;
limits from the response headers and Groq's docs):

| Model | Tokens per minute | Requests per day | Fit for review |
|---|---|---|---|
| `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b` | 8K | 100 (200K tokens per day) | Good: strict structured outputs, 131K context |
| `openai/gpt-oss-safeguard-20b` | 2K | 100 | Small diffs only (the default) |
| `allam-2-7b` | 6K | 100 | No: 4K context, Arabic-first |

(`llama-3.3-70b-versatile` and `llama-3.1-8b-instant` were shut down on 16/08/2026; `meta-models/muse-spark-open`
and `minimaxai/minimax-m2.7` are limited preview or Enterprise only.)

**Why the default is the small model.** In the author's setup other automations already use the three 8K models
of the same Groq organization and sometimes exhaust their daily tokens, so the default stays off them:
`openai/gpt-oss-safeguard-20b` is a gpt-oss-20b fine-tune; with 2K tokens per minute one request fits about 1.3 KB of
diff (measured: a 1.3 KB diff with the 600-token answer cap used 1,948 tokens and found the planted bug), and a run
makes at most three requests, a minute apart. Bigger files are listed as not reviewed. One run costs at most about
6K tokens, so a busy PR cannot burn the day's quota.

**For real capacity**, use a Groq organization of its own for CI (its own quota) or a key no other automation shares,
and set:

```yaml
    with:
      ai-model: openai/gpt-oss-120b
      max-chunk-chars: 12000      # about 5K tokens per request, under the 8K tokens-per-minute limit
      max-output-tokens: 2500
      max-requests: 4
      time-budget: 300
```

A multi-request review waits for the per-minute window (`Retry-After`) within `time-budget`.

## The comment

One comment per PR, found again by a hidden marker
(`<!-- pr-review:sticky checklist=v1 tool=2.7.1 -->`, which also records the checklist version) and edited on
each push. It shows:

- the scan result (and its output, folded);
- which model, at which endpoint, produced the findings, and that they are **unverified suggestions** from one pass
  over the diff;
- each finding: severity, `file:line`, claim, trigger, the score, and its checklist (folded);
- how many findings were dropped as malformed, and which files were not reviewed and why (deleted, binary,
  lockfile, too large, over the budget, request failed).

The same text goes to the job summary, and the findings (with their checklists) are kept as the run artifact
`pr-review-findings` for 30 days: that is the raw material for training the triage model.

**Soft failure.** No key, an exhausted free quota (HTTP 429 beyond the time budget), a rejected key, a provider
outage or an unparseable reply each becomes a line in the comment; the job still succeeds. A crash of the review
script itself is reported the same way. Only the scan can fail the job, and only with `fail-on-violations: true`.

## The checklist (feature schema)

[`checklist.json`](checklist.json) holds the questions the model answers with true/false for every finding,
and its `version`. It is the feature schema of the future triage classifier: change a question's meaning, or add
or remove one, and bump the version (the marker and the artifact record it, and a triage model trained on another
version is refused).

| Feature | Question (abridged) |
|---|---|
| `quotes_changed_code` | Points at a line this diff adds or changes |
| `trigger_reachable_from_changed_code` | The trigger can reach the changed code through a visible caller or input |
| `guard_checked_and_absent` | Looked for a preventing check and none is visible |
| `contradicts_tests_or_docs` | Contradicts a test, comment or document in the diff |
| `is_style_or_naming` | Really about style, naming or taste |
| `depends_on_future_change` | Only a problem if other code changes later |
| `mentions_concrete_input` | The trigger names a concrete input or sequence |

Besides the model's answers, the artifact records `observed.line_is_added` (whether the cited line is one the
diff adds), computed by the script, not by the model.

## Triage model

Without a triage file the comment shows the model's own `confidence`, labelled **uncalibrated**. With one:

```json
{"checklist_version": 1,
 "weights": {"quotes_changed_code": 1.4, "trigger_reachable_from_changed_code": 1.1,
             "guard_checked_and_absent": 0.9, "contradicts_tests_or_docs": 0.6, "is_style_or_naming": -2.5,
             "depends_on_future_change": -1.2, "mentions_concrete_input": 0.8},
 "bias": -1.5, "threshold": 0.5}
```

(the numbers are an illustration, not a trained model), each finding gets `p = sigmoid(w · x + b)` with `x` the
checklist booleans as 0/1. Findings with `p` below `threshold` go into a collapsed "below the triage threshold"
section. The file must name exactly the features of the checklist version in use; otherwise it is ignored and the
comment says why. No model is shipped, because the one trained learned nothing:
[Training the triage model](#training-the-triage-model) has the method and the numbers.

## Training the triage model

[`triage/`](triage/) trains the weights file above and judges it honestly before anyone enables it.

**Data.** The labelled findings are those of the [skill evals](../../skills/skill-evals/README.md)
(`results/**/results.json`: Claude reviewers on the hexagonal-check, structural-review, adversarial-review and
adversarial-review-hard cases). Each one is matched again against the current ground truth: an expected finding is
**real**, a planted non-issue or a finding the ground truth does not list is a **false alarm**, a debatable or
out-of-scope one is left out. The same text in another repeat or results file counts once. Of 769 unique
findings, 520 are labelled (432 real, 88 false alarms) and 249 neutral. The 432 real ones are rephrasings of only
32 planted bugs, so at most 4 per bug are kept (with a weight that restores the rest): a sample of 212 findings,
125 real and 87 false alarms.

**Features from the production model.** Weights learned on another model's answers would not transfer, so
[`extract_features.py`](triage/extract_features.py) asks `openai/gpt-oss-safeguard-20b` on Groq, with
`pr_review.py`'s own system prompt, user prompt, strict schema, client and validator. The code around the cited
line goes in as a diff (lines the case's `CHANGE.diff` adds are `+`, at most 1,000 characters, as in a CI request),
plus a block that lists the candidate and asks the checklist about it instead of a fresh review. One candidate per
request: the model's 2K tokens per minute leave no room for two (a request of about 1,900 tokens; Groq refuses
one whose prompt plus `max_tokens` passes 2,000 before running it, so the script shrinks the code window until
a quarter of the characters plus `max_tokens` fits, and again on a 413; an answer cut off at the token cap is asked
once more with 200 more tokens). The model allows
about 100 requests a day, shared with every CI run of the same Groq organization, so the script is resumable
(every answer goes to a JSONL cache keyed by a hash), throttles to the per-minute window, waits on short 429s,
stops on the daily quota, and leaves 20 requests a day for the CI. It never calls the models other automations
use.

```bash
python triage/extract_features.py plan      # candidates, labels, request plan
AI_API_KEY=... python triage/extract_features.py run   # resumable; exit 3 = run again later
python triage/extract_features.py export    # dataset.jsonl: features + labels, no key, no prompt
python triage/train_triage.py               # results.md, and triage-model.json only if it earns it
python -m unittest -v triage/test_triage.py
```

**Training and judging.** [`train_triage.py`](triage/train_triage.py): L2-regularised logistic regression in
plain Python (Newton's method). 5-fold split **by case** (all findings of a case on one side, so rephrasings
never leak), stratified so every fold has real findings and false alarms, repeated with 5 seeds; inside each
training part a second split by case chooses lambda (log-loss) and the threshold (the highest that keeps 95% of
the real findings). It is compared on the held-out cases with (a) keeping everything and (b) the model's own
`confidence` with a threshold chosen the same way: precision, recall and F1 of the kept findings, Brier score,
ROC AUC and a reliability table, mean ± spread over the folds. The weights file is written only if the model
beats both on F1 in most folds and on Brier; otherwise nothing ships.

**Result (22/12/2026): negative, so no model is shipped.** 210 findings of 29 cases ([dataset](triage/dataset.jsonl),
[full report](triage/results.md)):

| On cases the model had not seen | F1 | False alarms removed | ROC AUC |
|---|---|---|---|
| keep every finding | 0.87 ± 0.11 | 0 % | 0.50 |
| the reviewer's own `confidence` | 0.86 ± 0.11 | 1 % | 0.57 ± 0.10 |
| triage model | 0.87 ± 0.11 | 0 % | 0.52 ± 0.06 |

The model kept everything in the 25 test folds: it gives every finding nearly the same probability. The fault is in
the answers it learns from, not in the fit: the CI's small model says yes to "the trigger is reachable" for 93 % of
the real findings and 95 % of the false alarms, and to "I checked for a guard and there is none" for 46 % and 56 %. A
checklist answered by the model that made the claim, or by one like it, repeats the claim. The booleans still make a
finding easier to check by hand, and the `confidence` shown in the comment should be read as barely better than chance.

What it does not show: that no classifier can work. The findings were written by Claude reviewers on small planted
cases, two could not be asked (too long for the free plan), and 28 false alarms are labelled only by default (without
them the result is the same). Next to try would be features that are measured instead of asked, such as whether the
cited line is in the diff or whether a test covers it, and labels from real pull requests.

The sample was fixed on 20/12, before the first answer; results recorded later for the same cases are left out.

## Security

- **`on: pull_request` only**, never `pull_request_target`: a PR from a fork runs with a read-only token and no
  secrets, so fork code never meets a write token or the API key. (In that case the AI step is skipped and the
  comment cannot be posted; the result stays in the job summary.)
- **Minimal permissions**: the job asks for `contents: read` and `pull-requests: write`, and nothing else; the
  caller grants them on its job and sets `permissions: {}` for the rest.
- **Pinned actions**: `actions/checkout` and `actions/upload-artifact` by full commit SHA. The review tools are
  checked out at the exact commit of the reusable workflow the caller pinned (`job.workflow_sha`).
- **The PR's code is read, never run**: `git diff` with `--no-ext-diff --no-textconv`, the scan parses imports,
  Python runs in isolated mode (`-I`), and checkouts keep no credentials (`persist-credentials: false`).
- **The diff is untrusted input**: it goes to the model between `<untrusted-NONCE>` markers with a random nonce
  per run (any copy of the marker inside the diff is redacted), and the system prompt says never to follow
  instructions inside them. The model's text is untrusted output: in the comment it is escaped (no HTML, links,
  images or @mentions) and truncated.
- **No secrets in logs**: the key comes from the secret as an environment variable, is never printed, and is
  redacted from any provider error that is shown.
- **A PR can edit the scan's config** (it is read from the PR's checkout): treat the scan as a review aid, and
  protect the branch with a required review if the config itself matters.

## Run it locally

```bash
python -m unittest -v ci/pr-review/test_pr_review.py     # 31 tests, stub provider and stub GitHub on localhost
AI_API_KEY=... python ci/pr-review/pr_review.py --repo-dir <repo> --base-sha <base> --head-sha <head> \
    --hexagonal-config hexagonal.json --no-post --comment-out comment.md
```
