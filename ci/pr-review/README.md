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
comment says why. No model is trained or shipped yet.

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
