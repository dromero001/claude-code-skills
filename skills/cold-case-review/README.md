# cold-case-review

**What was decided here, and does anybody know why?** Code shows the first and almost never the second. This skill investigates a pull
request, a merge request, a branch or a whole application and writes a case file for the people who have to approve it, maintain it
or inherit it: a short PDF to share, and the same in Markdown.

> 🇪🇸 Resumen en español al final.

It gives no verdict and it is not a bug hunt: [`structural-review`](../structural-review/SKILL.md), [`adversarial-review`](../adversarial-review/README.md)
and the reviewer subagents do that. This one makes a change understandable to somebody who did not write it, which is
increasingly everybody.

## What is in the file

| Section | What it answers |
|---|---|
| **The case** | What changes and for whom, and up to three things to look at first |
| **The evidence** | Up to 8 decisions (12 for an application), each with its code, its motive, the alternative and what follows from it |
| **Contradictions** | Where the code departs from the design document or the ticket: missing, partly done, done differently, not asked for |
| **Dangers** | Concrete risks: how each one happens and what would avoid it |
| **Questions for the author** | What the evidence does not explain |
| **Not examined** | What was left out |

Every motive is marked:

| Motive | Means |
|---|---|
| **Documented** | somebody wrote the reason down, and it is quoted |
| **Inferred** | the code suggests it; nobody wrote it |
| **Unknown** | nothing explains it, so it becomes a question |

## Why there is a script

The risk of a report like this is a model inventing plausible reasons. The agent writes a case file with claims, and
[`scripts/cold_case.py`](scripts/cold_case.py) checks what can be checked before writing anything:

- **The code** is never typed by the agent. It gives a file and its lines, and the script reads them from the commit.
- **Quotes** have to be in their source (a document in the commit, a commit message, or a local file with the ticket), word for word.
- **Each decision** of a change has to show in lines that the change touches.
- **An unknown motive** needs at least one question for the author.

It does not check whether an explanation is right, and the report says so on its last page.

```console
$ python scripts/cold_case.py build case.json --repo . --out report
error: decision 2 motive: the quote is not in source S1
error: decision 4: none of its evidence is in the lines this change touches
2 thing(s) do not hold up; nothing written
```

Values that look like passwords, tokens or private keys are hidden. It is a safety net, not a guarantee: read the PDF before sharing it.

## Requirements and limits

- Python 3.10 or later (standard library only) and git. The PDF is printed by the Chrome, Edge or Chromium already installed; without one you
  still get the Markdown and an HTML page to print.
- Works with a local clone. GitHub and GitLab links go to the exact lines. Tickets from Jira or any other system have to be pasted or exported
  to a text file: there is no connector yet.
- Reports in English and Spanish.
- Everything stays on your machine. It can post the Markdown as a comment on the pull request, only if you ask.

## Measured

Small invented changes with known answers: decisions whose reason is written, decisions whose reason is not, and departures from what was asked. Three repeats per case, with and without the skill
(30/12/2026). The answers and the rule for deciding were committed before each run.

| Second set, 6 new cases, without → with | Recall | Precision | F1 | Unwritten reasons passed off as documented |
|---|---|---|---|---|
| Haiku | 0.71 → 0.92 | 0.66 → 0.88 | 0.68 ± 0.15 → **0.90 ± 0.04** | 9 → 2 of 24 |
| Sonnet | 0.73 → 0.81 | 0.64 → 0.81 | 0.68 ± 0.04 → **0.81** | 9 → 6 of 24 |
| Opus | 0.98 → 1.00 | 0.89 → 0.91 | 0.93 ± 0.04 → 0.95 ± 0.03 | 1 → 0 of 24 |

- **Recommended with Haiku and Sonnet.** With Opus the difference is noise: it already tells a reason from a guess on these cases.
- **The first set showed no gain** (F1 0.81 → 0.83 with Sonnet, 0.86 → 0.87 with Haiku). Its cases were easier and its answers counted some true entries as false alarms.
  [What happened, and why there was a second one](../skill-evals/evals/cold-case-review/PLAN.md).
- **It still fails.** With the skill, Haiku and Sonnet go on taking "as agreed on Tuesday" for a reason, and Sonnet accepts a 40 % limit that a decision record states and does not explain.
- It costs 30 to 60 % more than asking without it.
- These sets measure the method. The script and the PDF were tried in two clean sessions on real repositories: a pull request (5 pages, 138 seconds, $0.43 with Sonnet) and a whole
  application, whose quotes and lines all held up at the first check. In that second one the session was not allowed to run the script, so the check was run afterwards.

## Tests

```bash
cd scripts && python -m unittest test_cold_case
```

## En español

Investiga una pull request, una merge request, una rama o una aplicación entera y escribe un expediente para sus revisores humanos, en PDF y en
Markdown: las decisiones con el código donde se ven, los desvíos respecto al diseño o al ticket, los riesgos y las preguntas para el
autor. No da veredicto.

Cada motivo va marcado como **documentado** (con su cita), **deducido** o **sin determinar**. Para que no se invente nada, un programa lee el
código directamente del commit y rechaza las citas que no están, palabra por palabra, en su fuente. Lo que no comprueba es si las
explicaciones son acertadas, y el propio informe lo dice.

Medida con casos de respuesta conocida: mejora con Haiku (F1 de 0,68 a 0,90) y con Sonnet (de 0,68 a 0,81); con Opus la diferencia es ruido. En un primer
conjunto más fácil no se vio mejora. Aún falla: con Haiku y Sonnet, «lo acordamos el martes» sigue pasando por un motivo.

Todo se queda en tu equipo.
