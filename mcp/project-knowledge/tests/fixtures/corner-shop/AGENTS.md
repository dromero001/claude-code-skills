# Working rules

- Every change starts with a failing test; no production code without a test that would fail without it.
- Money is an integer number of cents (`Money`), never a floating-point number. See ADR-0003.
- Use the words of `docs/GLOSSARY.md` in code, documentation and interface text.
- Domain events leave a module only through the transactional outbox (ADR-0005).

## Commits

- One purpose per commit, with the message in the imperative ("Add refund reason").
- Run `make check` before pushing.
