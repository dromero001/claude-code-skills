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
- **Not measured yet**, unlike the other skills of this repository. It has been tried on one real pull request.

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

Todo se queda en tu equipo. Todavía no está medida como las demás skills del repositorio.
