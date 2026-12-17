---
name: domain-glossary
description: Build and keep a glossary of the project's domain vocabulary — one agreed word per concept, with its meaning, the words to avoid and where it appears in the code — and check that code, documentation and conversation stick to it. Use when starting a project or a new area of it, when the same thing is being called by different names (or one name means different things), when naming types, tables, endpoints or screens, and when the user asks for a glossary, shared vocabulary or domain model.
---

# Domain glossary

When the user says "booking", the code says `Reservation`, the database says `orders` and the documentation says
"trip", every conversation costs a translation and every translation is a chance for a bug. This skill keeps **one word
per concept**, agreed with the user, written down, and used everywhere.

## Where it lives

`docs/GLOSSARY.md` unless the project already has a glossary elsewhere (check the `README` and `docs/`). Commit it like
code: it changes when the domain is understood better.

## Entry shape

```markdown
### <Term>
**Means:** <one or two sentences, in the user's words, precise enough to decide whether something is or is not one>
**Not:** <close concepts it must not be confused with, each with the difference>
**Avoid:** <synonyms that must not be used for it, and why>
**In the code:** <the type, table, field, endpoint or screen that represents it>
**Decided:** <date and source: the user's message, the brief, the spec section>
```

Group entries by area of the domain (for example *Search*, *Pricing*, *Accounts*), alphabetically inside each group.

## Building it

1. **Collect candidates** from the brief, the specification, the conversation, the user interface texts and the code:
   the nouns and verbs that name things the business cares about, not technical plumbing (`Controller`, `DTO`, `utils`
   are not domain terms).
2. **Find the problems**, and list each one with its evidence (where each word appears):
   - **Synonyms:** two or more words for one concept ("client", "customer", "user").
   - **Homonyms:** one word for two concepts ("price" as the amount the seller asks and as the amount the buyer pays
     after fees).
   - **Vague words** that need a definition to be useful ("active", "available", "valid").
   - **Code that disagrees** with the user's words.
3. **Ask the user**, one problem at a time, with your recommendation and its reason: which word to keep, what exactly
   it means, how to tell it apart from its neighbours. The vocabulary belongs to the user's domain: **never settle a term
   or a definition yourself**, and never pick "the more common one" as a default without asking (see `clarify-first`).
4. **Write the entries** with the user's answers and the date.

## Keeping it alive

- **When naming anything new** (a type, a column, an endpoint, a label), look it up first. If the concept is in the
  glossary, use its term exactly; if it is not, propose an entry and ask before naming it.
- **When the user uses a word the glossary avoids**, keep working, but point it out once and ask whether the glossary
  should change ("you said *client*; the glossary uses *customer*, for X. Keep *customer*?").
- **When reviewing a change**, flag new code, documentation or interface text that uses an avoided word, or a term with
  a different meaning than its entry.
- **When a definition turns out wrong**, ask, update the entry with the new date and source, and list the places in the
  code and documentation that need renaming as a task — do not rename silently.

## Red flags

- Two names for the same thing in the same pull request.
- A new class or table named with a word that is not in the glossary.
- "Everyone knows what *X* means" — then it is quick to write down; ask.
- Renaming something in the code because a word "sounds better", without the user's decision.
