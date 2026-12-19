# Tune — `hexagonal-check`

Proposer: `opus` · agent: `sonnet` · repeats: 2

**Decision: ACCEPTED** (train F1 gain +0.158)


## Rationale

The false positives all come from over-reporting. Agents flagged things the outer layers are allowed to do: bootstrap wiring concrete adapters, a controller passing now() in as a parameter, and an adapter using a JSON library. They also repeated consequences of a violation they had already listed, filed acceptable items or general code-quality nits as violations, and in one case listed something while saying it was fine. The revision clarifies the scope of the bootstrap, time and adapter-library rules. It also adds a short "what goes under Violations" rule: one entry per root cause, stated where the rule is broken, with no follow-on effects and nothing outside architecture.

(Proposed by opus from the train errors of the sonnet run. The first attempt was rejected before running by the overfitting guard, because it used the plain word "Wiring", which is also the name of a fixture file. The guard was narrowed to identifier-shaped names, and this same proposal was then measured with --candidate.)

## Numbers (all cases)

| Metric | `before` | `after` |
|---|---|---|
| Recall | 1.00 | 1.00 |
| Precision | 0.71 ± 0.03 (0.69–0.73) | 1.00 |
| F1 | 0.83 ± 0.02 (0.81–0.85) | 1.00 |
| False positives / case | 0.5 ± 0.1 (0.4–0.5) | 0.0 |
| Verdict accuracy | 1.00 | 1.00 |
| Cost (USD) per repeat | $0.58 ± $0.01 ($0.58–$0.59) | $0.57 ± $0.00 ($0.57–$0.57) |
| Agent time (s) per repeat | 117.5 ± 0.9 (116.9–118.1) | 115.8 ± 2.9 (113.7–117.8) |
| Tokens per repeat | 512,187 ± 14,128 (502,197–522,177) | 504,105 ± 940 (503,440–504,770) |
| Failed runs | 0 | 0 |

## Diff

```diff
--- SKILL.md (current)
+++ SKILL.md (proposed)
@@ -51,7 +51,9 @@
 - Application depends only on the domain; it never imports an adapter, a framework type or a driver.
 - Adapters depend on application and domain, **never on another adapter** (a REST controller calling a JPA
   repository directly skips the use case).
-- Bootstrap may depend on everything; nothing depends on bootstrap.
+- Bootstrap may depend on everything; nothing depends on bootstrap. Wiring that constructs or injects concrete
+  adapters, framework repositories or beans is bootstrap doing its job — never a finding, not even as a consequence
+  of a violation elsewhere.
 
 **Ports**
 - Output ports are interfaces **declared by the inside** (application or domain) in its own terms
@@ -66,9 +68,13 @@
 - No framework annotations on domain or application types (`@Service`, `@Component`, `@Transactional`, `@Inject`)
   unless the project made that trade-off explicitly in a recorded decision — then note it, do not flag it.
 - Time, randomness, ids and configuration reach the inside through ports or parameters (`Clock`, `IdGenerator`),
-  not static calls (`LocalDateTime.now()`, `UUID.randomUUID()`, `Date.now()`, `os.environ`).
+  not static calls (`LocalDateTime.now()`, `UUID.randomUUID()`, `Date.now()`, `os.environ`). This rule is about
+  domain and application code only: an adapter or controller that reads the clock and passes the value in as a
+  parameter is the correct pattern.
 - Exceptions: adapters translate infrastructure errors into domain/application errors; a `SQLException` or an HTTP
   client error never reaches a use case's caller.
+- Frameworks and libraries used *inside an adapter* (an ORM, a JSON mapper, an HTTP client) are what adapters are for;
+  they are not leaks.
 
 **Tests**
 - The domain and the use cases are tested without starting the framework, with in-memory adapters or fakes of the
@@ -102,6 +108,11 @@
 promise); leaks of entities, DTOs or framework types are next; missing ports, static time/ids and missing tests after
 that. Write the report in the language of the request.
 
+What goes under Violations: only breaches of the rules in step 3, one entry per root cause, at the place where the
+rule is broken. Do not add separate entries for consequences of a violation you already listed ("this follows from…"),
+for things you checked and found acceptable (those go under Healthy or nowhere), or for general code quality outside
+the architecture (naming, duplicated constants, message texts).
+
 ## 5. Leave a guard
 
 A check that is not repeated decays. Propose — or add, if the user asked for changes — an architecture test that
@@ -131,3 +142,4 @@
 - The scan passed, so you skipped step 3 (entities, DTOs and static clocks are invisible to it).
 - A controller with business rules because "it is only a few lines".
 - No guard: the next change can undo everything you checked.
+
```
