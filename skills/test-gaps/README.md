# test-gaps

**Would the tests of this change fail if the change were wrong?** "All green" does not answer that. This skill does,
the way a tester would: it lists what the change promises, finds which tests reach each changed function, makes
small deliberate bugs on the changed lines to see which ones the tests let through, and reads the tests for what no
script can see. It ends with each gap, the smallest test that closes it, and a verdict: **ADEQUATE** or **GAPS**.

> 🇪🇸 Resumen en español al final.

It is the reviewer's counterpart of [`test-first`](../test-first/SKILL.md): test-first is how tests get written while
coding; test-gaps judges, afterwards, whether the tests that came with a change are good enough.

## What it does

| Step | How | What it catches |
|---|---|---|
| **1. Behaviours** the change promises, with the boundary, error, empty, effect and timing cases they imply | reading the ticket / description / diff | the list the tests are judged against |
| **2. Map** each changed function to the tests that reach it | [`scripts/map_tests.py`](scripts/map_tests.py) | functions no test calls; functions only ever **mocked** (no test runs their real code); reached only through a caller |
| **3. Mutation check on the changed lines only** | [`scripts/mutate_diff.py`](scripts/mutate_diff.py) | lines that can be wrong with every test green: an untested boundary (`>=` → `>`), an and/or nobody isolated, a call or `raise` nobody checks, a value nobody asserts |
| **4. Test review** | the checklist in [`SKILL.md`](SKILL.md) | assertions that cannot fail (`assertIsNotNone`, `< 80`), tests of a mock, missing cases, coupling to the implementation, flaky patterns (`sleep`, the real clock, unseeded randomness, order dependence), tests that pass with the feature removed |
| **5. Report** | findings by severity, each with the smallest test to add; equivalent mutants listed with a reason | `ADEQUATE` or `GAPS` |

## The scripts

Python 3, **standard library only**, nothing to install. Both read the change from a diff file whose changes are
already applied (`--diff change.diff`) or from git (`--git main...HEAD`, `--git HEAD~3 HEAD`; default: uncommitted
changes), and understand **Python, Java, Kotlin, C#, JavaScript and TypeScript** (functions, methods, Kotlin `init`
blocks, arrow functions; test cases by `test_*`, `@Test`/`@ParameterizedTest`, `[Fact]`/`[Test]`/`[TestMethod]`,
`it(…)`/`test(…)`).

### `map_tests.py` - which tests reach the change

```bash
python scripts/map_tests.py <project> --git main...HEAD [--json map.json]
```

### `mutate_diff.py` - which wrong versions of the changed lines the tests let through

```bash
python scripts/mutate_diff.py <project> --git main...HEAD --dry-run          # list the mutants, run nothing
python scripts/mutate_diff.py <project> --git main...HEAD                    # test command detected
python scripts/mutate_diff.py <project> --diff change.diff --test-cmd "pytest -x -q tests/unit" \
       --max-mutants 30 --timeout 120 --json mutants.json
```

| Operator | Example | A survivor means no test… |
|---|---|---|
| `boundary` | `>=` → `>`, `<` → `<=` | sits exactly on the limit |
| `equality` | `==` ↔ `!=`, `is` ↔ `is not`, `===` ↔ `!==` | has the comparison both true and false |
| `negate-condition` | `if c` → `if not (c)`, remove `not` / `!` | takes both branches |
| `and-or` | `and` ↔ `or`, `&&` ↔ `\|\|` | has exactly one operand true |
| `return-value` | `return x` → `return None`/`null`/`0`/`false`, `True` ↔ `False` | asserts the returned value |
| `remove-call` | `audit.record(...)` → `pass` / `;` / `Unit` | checks the call's effect |
| `remove-raise` | `raise E(...)` / `throw E(...)` → `pass` / `;` | triggers the error |
| `arithmetic` | `+` ↔ `-`, `*` ↔ `/`, `+=` ↔ `-=` | asserts the exact computed value |
| `constant` | `30` → `31`, `0` ↔ `1` | tests the limit the constant sets |

How it stays safe and predictable:

- **The project is never written.** It is copied once to a temporary folder (without `.git` and caches); each mutant
  is written into the copy alone, the tests run, the original bytes are put back, and the copy is deleted at the end
  (also on errors). Every write is checked to land inside the copy. The tests prove it: they hash every file of the
  project, with its modification time, before and after real runs - including CRLF files, a red suite and a timeout.
- **Only added lines** of non-test source files are mutated; strings, comments, imports, annotations and decorators
  are left alone; generics and arrows are not mistaken for comparisons. A line whose text no longer matches the diff
  is skipped and reported (`stale diff?`).
- **The suite must be green first**; otherwise it stops (exit code 2) instead of reporting nonsense.
- **Budget**: `--max-mutants` (default 30) is shared round-robin, so every changed line gets a mutant before any line
  gets two; the order is deterministic. `--timeout` per run defaults to 5 × the baseline run (at least 30 s); the whole
  process tree is killed on timeout, and tests run at below-normal priority. `--operators` picks a subset,
  `--exclude` and `--link` keep big folders (like `node_modules`) out of the copy.
- **Outcomes**: KILLED, SURVIVED, TIMEOUT (counted as detected - usually an endless loop) and INVALID (does not parse,
  checked before running for Python, or a compile error in the output; not counted). Exit code 0 when nothing
  survived, 1 when something did, 2 when it could not run.
- The test command is detected (`.\gradlew.bat test`/`./gradlew test`, `mvnw`/`mvn -q test`, `dotnet test`,
  `npm test`, pytest when configured, else `python -m unittest`), or given with `--test-cmd` - narrow it to the
  tests of the changed module on a slow build.

## A real run

On this repository's commit [`f16cf2d`](https://github.com/dromero001/claude-code-skills/commit/f16cf2d)
(skill-evals learned to attach an MCP server and to record tool calls; 128 lines added, 7 new tests):

```console
$ python skills/test-gaps/scripts/map_tests.py . --git f16cf2d~1 f16cf2d
skills/skill-evals/scripts/agent.py
  RunSpec.from_condition (lines 93-109, changed 100-104,108-109) - DIRECT
  build_command (lines 149-186, changed 150-156,173-175) - DIRECT
  _tool_input_text (lines 240-245, changed 240-245) - UNTESTED
    no test calls it, directly or through one caller
  _tool_calls (lines 248-260, changed 248-260) - INDIRECT
    indirect:  …test_agent.py::ParseResultTest.test_a_verbose_transcript_gives_the_result_and_the_tool_calls (via parse_result)
  parse_result (lines 263-306, changed 268-275,296-297,305-306) - DIRECT
5 changed function(s): 3 direct, 1 indirect, 1 untested
(test lists shortened)

$ python skills/test-gaps/scripts/mutate_diff.py . --git f16cf2d~1 f16cf2d --max-mutants 40 \
         --test-cmd "cd skills/skill-evals/scripts && python -m unittest -q"
baseline: tests pass in 0.7 s; timeout per mutant 30 s
…
mutate_diff: 37 mutant(s) on 23 changed line(s) in 1 file(s) (37 possible, budget 40); source: git diff f16cf2d~1 f16cf2d
skipped: skills/skill-evals/scripts/test_agent.py: test file (tests are not mutated)
KILLED 33 | SURVIVED 4 | TIMEOUT 0 | INVALID 0   mutation score 89% (33/37)

Surviving mutants - the tests still pass with this line made wrong:
1. skills/skill-evals/scripts/agent.py:245:12 [return-value] return json.dumps(inp, ensure_ascii=False) -> return None   in _tool_input_text
   a test should pin it down: a test asserting the exact value returned here (not only that something was returned)
2. skills/skill-evals/scripts/agent.py:252:42 [and-or] or -> and   in _tool_calls
   line: if not isinstance(message, dict) or message.get("type") != "assistant":
3. skills/skill-evals/scripts/agent.py:275:25 [constant] 1 -> 0   in parse_result
   line: data = results[-1]
4. skills/skill-evals/scripts/agent.py:296:104 [and-or] or -> and   in parse_result
   line: models=sorted(...), result_text=data.get("result") or "",
(hints shortened)
```

Judged by hand, as the skill asks:

| Survivor | Verdict |
|---|---|
| 1 · the JSON fallback of the tool log | **real gap** (low): no test logs a tool call whose input has none of the known keys (an `Edit`, say) |
| 2 · `or` → `and` when skipping non-assistant messages | **equivalent in practice**: user and result messages carry no `tool_use` blocks, so they are skipped one way or the other; it would only matter for a malformed transcript |
| 3 · `results[-1]` → `results[0]` | **low**: the CLI writes one result per transcript, so first = last; a test with two results would pin "the last one wins" |
| 4 · `result_text=… or ""` → `and ""` | **a real gap, but not this change's**: `result_text` is recorded in every run and no test asserts it - yet it predates the commit, whose diff touched that line only to add an argument after it |

And what the scripts did not show, found by reading the tests as step 4 asks: the description says `mcp_config` is
"one path or a list of paths", and only the single path is tested. `map_tests.py` called `_tool_input_text` UNTESTED
because it follows one caller and the tests reach it two calls deep; what no test reaches is its JSON fallback.

So: 33 of 37 small bugs on the changed lines would have been caught; two gaps in the new behaviour (the JSON fallback
of the log, the list form of `mcp_config`), one older gap, two survivors that do not matter - with evidence, in about
30 seconds of test runs. The same `map_tests.py` and `--dry-run` work on JVM
projects (checked on a private Kotlin/Spring repository); running the mutants there needs the project's own build,
which is slower - minutes, not seconds.

## Measured

With [`skill-evals`](../skill-evals/README.md), on 2026-12-20 (Claude Code 2.1.328), same prompt for both conditions
("judge whether the tests of this change are good enough … verdict ADEQUATE or GAPS"); the skill is the only
difference. The agent may run `python -m unittest`; with the skill it may also run the skill's scripts. Ground truth
written before the measured runs. Raw outputs and every match decision are in
[`results/test-gaps/`](../skill-evals/results/test-gaps/) and [`results/test-gaps-real/`](../skill-evals/results/test-gaps-real/).

**Set 1 - [10 small Python changes](../skill-evals/evals/test-gaps/evalset.json)**: eight with known gaps (an
inclusive threshold never tested at the limit, an error path never triggered, `assertIsNotNone` plus an untested
cap, the changed function only ever patched, the empty case, `sleep` + the real clock plus an untested default
expiry, an audit call nobody asserts, an `and` and a day boundary never isolated) and two whose tests are adequate,
one of them with an equivalent mutant. Each fixture was checked with `mutate_diff.py` before any run. 2 repeats.

| Model | Condition | Recall | Precision | F1 | FP / case | Verdict | Cost / repeat | Time / repeat |
|---|---|---|---|---|---|---|---|---|
| Sonnet | baseline | 1.00 | 0.92 ± 0.11 | 0.96 ± 0.06 | 0.1 | 1.00 | $0.23 | 101 s |
| Sonnet | with skill | 1.00 | 0.85 ± 0.09 | 0.92 ± 0.05 | 0.2 | 1.00 | $0.49 | 140 s |
| Sonnet, judge for unplaced findings | baseline · with skill | 1.00 · 1.00 | 0.92 · 0.92 | 0.96 · 0.96 | 0.1 · 0.1 | 1.00 · 1.00 | | |
| Haiku | baseline | 0.91 | 0.72 ± 0.07 | 0.80 ± 0.05 | 0.4 | 0.85 | $0.03 | 208 s |
| Haiku | with skill | **0.95** | **0.96 ± 0.06** | **0.95 ± 0.00** | **0.1** | **0.95** | $0.04 | 207 s |

**Set 2 - [one real change](../skill-evals/evals/test-gaps/evalset-real.json)**: this repository's commit `f16cf2d`
(the one in "A real run" above) reduced to its two Python files; two gaps in the new behaviour. 3 repeats.

| Model | Condition | Recall | Precision | FP / run | Cost / run |
|---|---|---|---|---|---|
| Sonnet | baseline · with skill | 1.00 · 1.00 | 1.00 · 1.00 | 0 · 0 | $0.07 · $0.10 |
| Haiku | baseline · with skill | 1.00 · 1.00 | 0.78 · **1.00** | 0.7 · **0** | $0.01 · $0.01 |

**Set 3 - [one large change](../skill-evals/evals/test-gaps/LARGE.md)** (28/12/2026): 17 source files, the gaps spread among good tests, with the rule to withdraw the skill
written before the first run. Two versions, 5 repeats each, both with the ground truth corrected afterwards: the models had found real gaps in it.

| Gaps found, both rounds | Without the skill | With the skill |
|---|---|---|
| Sonnet, in reach of the mutation check | 40 of 40 | 39 of 40 |
| Sonnet, **out of its reach** | **17 of 35** | **0 of 35** |
| Haiku, in reach | 40 of 40 | 40 of 40 |
| Haiku, out of reach | 21 of 35 | 15 of 35 |

**By that rule the skill is withdrawn for Sonnet**, and stays for Haiku by the narrowest margin. A clean mutation report is not proof that nothing is missing. It is one invented change, so
the 35 are not independent cases; [what not to conclude](../skill-evals/evals/test-gaps/LARGE.md#what-not-to-conclude).

What the first two sets say - and do not say:

- **Sonnet: no gain, at about twice the cost.** Without the skill Sonnet already finds every planted gap on both
  sets and gets every verdict right - the sets sit at its ceiling. With the skill it ran both scripts in all 20 runs
  of set 1 and raised slightly more remarks; by the rules that cost precision (0.92 → 0.85), but the LLM judge placed
  those extra remarks as restatements of expected gaps, and then both conditions score the same.
- **Haiku: a real gain on set 1** - precision 0.72 → 0.96, F1 0.80 → 0.95, verdicts 0.85 → 0.95, false alarms per
  case 0.4 → 0.1, for one more cent per repeat. Without the skill Haiku asked for tests of things already tested or
  beside the point (round versus truncate or ceil where rounding is tested, negative sizes where 0 is tested, refund
  details on the audit case), judged the two adequate changes GAPS in 3 of 4 runs, and missed the untested 20 € cap
  in both repeats. With the skill it judged one adequate change GAPS once (the same rounding remark) and missed one of
  the two gaps of the refund window in one repeat. On set 2, Haiku without the skill added two debatable remarks per run on average; with it, none.
- **Much of Haiku's gain came from the method, not from the mutants.** Haiku often quoted the scripts' path, which the
  eval's permission rule did not match, so in 13 of its 20 skill runs at least one script call was denied, and
  `mutate_diff.py` actually ran in 7. In real use you approve the command; in the eval it was simply refused. This also
  means the eval under-measures the scripts with Haiku.
- **Small sets, few repeats**: 10 + 1 cases, 2-3 repeats. Differences smaller than the spread are noise. The cases
  are small enough to judge by reading; the scripts should matter more on large changes, where nobody reads every
  test - this eval does not show that, and the real run above is one example, not a measurement.
- The ground truth of set 2 was written before the runs, and the runs found real gaps it does not list (the keys
  `file_path`, `pattern`, `table`, `query` of the tool log are never exercised; tool calls are not checked on a failed
  run): they count as duplicates or false positives, not as wins.
- Spent: $2.15 on the measured runs above (Sonnet $1.45 + $0.50, Haiku $0.15 + $0.05; judge a few cents), plus about
  $0.30 of smoke runs while writing the skill. Those smoke runs changed the skill twice before measuring: the scripts
  became step zero (Sonnet skipped them when they were only step 2 and 3), and each script is run as a command of its
  own (a chained command with `cd` and a shell variable was denied).

## Tested

`python -m unittest` in `scripts/` - **50 tests**: diff parsing (git and `diff -u`, new and deleted files, pure
deletions, CRLF, no-newline markers, hunk counts), test-file conventions per language (`FeeTest.kt` yes, `Credit.kt`
and `Contest.cs` no), masking of strings and comments (Python prefixes and triple quotes, JS templates, C# verbatim,
Kotlin raw strings), function spans in five languages, the map (direct, indirect through a caller, mocked-only through
a `@patch` decorator, untested; JUnit, Kotest backtick names, Jest `test.each`, xUnit/MSTest), every operator and
what it must leave alone, the budget's round robin, determinism, stale lines, and real runs on small Python projects:
the boundary mutant that survives and is killed once the missing test is added, a red suite, an endless loop that times
out and is killed, an unparsable mutant, CRLF files restored byte for byte, the exit codes and the JSON, writes outside
the copy refused - with every file of the project hashed before and after.

## Limits

- **Textual, not semantic.** Operators are applied to text with masks for strings and comments, not to a syntax
  tree: no type information, so some mutants are invalid (reported, not counted) or equivalent (the skill asks for a
  one-line reason). A clean mutation score is not proof of good tests - a case the code does not handle at all has no
  line to mutate; that is what step 1 and the checklist are for.
- **The map is name-based.** Imports, names and call sites, one level of indirection: dependency injection,
  reflection, dynamic dispatch and same-named functions can mislead it; it is a starting point for reading.
- **Compiled languages are slower.** Each mutant is a full build plus tests (Gradle, Maven, .NET): narrow
  `--test-cmd` to the relevant tests and keep the budget small; the mutants are still listed instantly with
  `--dry-run`. The build must work on the machine (the JDK the project needs, its wrapper, offline caches).
- **Only added lines are mutated.** Deleted behaviour (a check the change removed) is for the reviewer to notice.
- **A copy per run.** Big working trees take time to copy; `--exclude` and `--link` help.

---

### 🇪🇸 En español

**test-gaps** responde a la pregunta de un tester: *¿fallarían los tests de este cambio si el cambio estuviera mal?*
Lista los comportamientos que promete el cambio (con sus límites, errores, casos vacíos y efectos), relaciona cada
función cambiada con los tests que la ejercitan (`map_tests.py`: directa, indirecta, solo simulada con mocks o sin
test), y hace **mutaciones solo en las líneas cambiadas** (`mutate_diff.py`: `>=` → `>`, `and` ↔ `or`, quitar una
llamada o un `raise`, devolver `None`…), una a una en una copia temporal —el proyecto nunca se toca— para ver cuáles
deja pasar la batería de tests. Después revisa lo que ningún script ve (aserciones que no pueden fallar, tests que
prueban el mock, casos que faltan, tests frágiles por `sleep` o el reloj real) y termina con cada hueco, el test más
pequeño que lo cierra y un veredicto **ADEQUATE** o **GAPS**. Python estándar, sin dependencias; Python, Java,
Kotlin, C#, JavaScript y TypeScript.

**No recomendada con Sonnet** (28/12/2026): en un cambio grande encontró 17 de los 35 huecos que la mutación no puede enseñar sin la skill, y ninguno con ella. Con Haiku se queda por poco. El plan, los errores de
nuestra propia referencia y los resultados están en [LARGE.md](../skill-evals/evals/test-gaps/LARGE.md).
