---
name: hexagonal-check
description: Check that a codebase really follows hexagonal architecture (ports and adapters) — dependencies point inward, the domain is free of frameworks and I/O, ports belong to the inside, adapters do not talk to each other — with a dependency scanner for Java, Kotlin, TypeScript/JavaScript, Python and C#, a findings report with file and line, and an architecture test that keeps the rules from breaking again. Use when the user asks to validate, audit or review the architecture of a project that claims to be hexagonal, clean or ports-and-adapters, before merging a change that adds modules or dependencies, or when setting up such a project.
---

# Hexagonal check

Hexagonal architecture promises one thing: **the inside does not know the outside**. Business rules can be tested
and changed without a database, a web framework or a message broker, and those can be replaced without touching the
rules. Folder names do not deliver that promise; dependency directions do. This skill checks the directions, the
contents of each layer and the seams between them, and leaves a test that guards them.

## 1. Map the layers

Find out where each layer lives before judging anything:

| Layer | Holds | Usual names |
|---|---|---|
| Domain | entities, value objects, domain services, domain events, business errors | `domain`, `model`, `core` |
| Application | use cases, input ports (what the app offers), output ports (what it needs), transactions | `application`, `usecase(s)`, `service`, `port(s)` |
| Adapters | implementations of ports: persistence, HTTP clients, messaging, files; and the driving side: REST controllers, CLI, UI, schedulers | `adapter(s)`, `infrastructure`, `infra`, `web`, `api`, `persistence` |
| Bootstrap | wiring, configuration, `main` | `config`, `bootstrap`, `app`, `main` |

Read the build files too: in a multi-module build (Gradle, Maven, .NET solutions, workspaces) the module
dependencies are the strongest evidence. If the layout does not match any of this, ask the user which package or
folder is which layer instead of guessing; write the mapping down, it is the input of every check below.

## 2. Run the dependency scan

`scripts/check_layers.py` (Python 3, standard library only) reads the imports of every source file and reports each
dependency that breaks the rules:

```bash
python <this skill>/scripts/check_layers.py <project-root>                 # layers guessed from common names
python <this skill>/scripts/check_layers.py <project-root> --config hexagonal.json   # explicit mapping (recommended)
python <this skill>/scripts/check_layers.py <project-root> --write-config  # writes the guessed mapping to edit
```

`<this skill>` is the folder this SKILL.md was loaded from: write its full path, because commands run from the project
folder, not from here.

The config (`<this skill>/examples/hexagonal.json` is a complete one to copy) lists each layer with the path fragments that belong to it, which layers it may depend on, and
imports it must never use (for example the domain must not import `org.springframework`, `jakarta.persistence`,
`com.fasterxml.jackson`, `java.sql`, `express`, `sqlalchemy`, `Microsoft.EntityFrameworkCore`). Fix the mapping until
every source file is assigned to a layer (`--show-unassigned` lists the rest), then read the violations. The script
is a first pass: it sees imports, not reflection, string-based wiring or generated code.

## 3. Check what the scan cannot see

Go through these by reading the code; each one is a finding when it fails.

**Direction**
- Domain depends on nothing but the language and pure libraries (no framework, no I/O, no logging framework).
- Application depends only on the domain; it never imports an adapter, a framework type or a driver.
- Adapters depend on application and domain, **never on another adapter** (a REST controller calling a JPA
  repository directly skips the use case).
- Bootstrap may depend on everything; nothing depends on bootstrap. Wiring that constructs or injects concrete
  adapters, framework repositories or beans is bootstrap doing its job — never a finding, not even as a consequence
  of a violation elsewhere.

**Ports**
- Output ports are interfaces **declared by the inside** (application or domain) in its own terms
  (`LoadAccount`, `PaymentSender`), not framework interfaces re-exported (`JpaRepository`, `RestTemplate`).
- Each output port has at least one adapter, and the use cases depend on the port, not on the adapter.
- Input ports (or the use case classes) are what driving adapters call; controllers hold no business rules.

**Leaks across the boundary**
- No persistence entity (`@Entity`, ORM model, table row) used as a domain object, and no domain object annotated
  for persistence or serialization.
- No transport types inside: HTTP requests/responses, DTOs, framework `ResponseEntity`, message envelopes.
- No framework annotations on domain or application types (`@Service`, `@Component`, `@Transactional`, `@Inject`)
  unless the project made that trade-off explicitly in a recorded decision — then note it, do not flag it.
- Time, randomness, ids and configuration reach the inside through ports or parameters (`Clock`, `IdGenerator`),
  not static calls (`LocalDateTime.now()`, `UUID.randomUUID()`, `Date.now()`, `os.environ`). This rule is about
  domain and application code only: an adapter or controller that reads the clock and passes the value in as a
  parameter is the correct pattern.
- Exceptions: adapters translate infrastructure errors into domain/application errors; a `SQLException` or an HTTP
  client error never reaches a use case's caller.
- Frameworks and libraries used *inside an adapter* (an ORM, a JSON mapper, an HTTP client) are what adapters are for;
  they are not leaks.

**Tests**
- The domain and the use cases are tested without starting the framework, with in-memory adapters or fakes of the
  ports.
- Each adapter has its own integration test against the real technology (database, HTTP stub, file).

## 4. Report

```markdown
# Hexagonal check — <project>

Layers: domain = <…> · application = <…> · adapters = <…> · bootstrap = <…>  (source: <build modules | packages | user>)
Scan: `python <this skill>/scripts/check_layers.py … --config …` → <n> violations in <n> files (<n> files unassigned)

## Violations (most severe first)
1. **[direction]** `<file:line>` — `application` imports `<adapter type>`. Fix: <port it should use / where to move it>.
2. **[leak]** `<file:line>` — domain type `Order` carries `@Entity`. Fix: separate persistence model + mapper in the adapter.
3. **[port]** …

## Healthy
<one line each for what is right: e.g. "domain has no framework imports", "all 6 output ports have adapters">

## Guard
<the architecture test added or proposed (step 5)>

## Verdict
HEXAGONAL · or · HEXAGONAL WITH EXCEPTIONS (<n> recorded trade-offs) · or · NOT YET (<n> violations)
```

Severity: a dependency in the wrong direction or an adapter-to-adapter call is the most severe (it breaks the
promise); leaks of entities, DTOs or framework types are next; missing ports, static time/ids and missing tests after
that. Write the report in the language of the request.

What goes under Violations: only breaches of the rules in step 3, one entry per root cause, at the place where the
rule is broken. Do not add separate entries for consequences of a violation you already listed ("this follows from…"),
for things you checked and found acceptable (those go under Healthy or nowhere), or for general code quality outside
the architecture (naming, duplicated constants, message texts).

## 5. Leave a guard

A check that is not repeated decays. Propose — or add, if the user asked for changes — an architecture test that
runs with the normal test suite, written against the mapping from step 1:

- **Java / Kotlin (JVM):** ArchUnit — `layeredArchitecture()` with `whereLayer("Domain").mayNotAccessAnyLayer()`,
  plus `noClasses().that().resideInAPackage("..domain..").should().dependOnClassesThat().resideInAnyPackage(
  "org.springframework..", "jakarta.persistence..")`. In Kotlin, Konsist is an alternative.
- **Multi-module builds:** the strongest guard is the build itself — the domain module simply has no dependency on
  frameworks, and the application module depends only on the domain module.
- **TypeScript / JavaScript:** dependency-cruiser with `forbidden` rules per folder.
- **Python:** import-linter with a `layers` contract (and `forbidden` contracts for framework imports in the domain).
- **C#:** NetArchTest or ArchUnitNET rules in a test project.
- **Any language:** copy `check_layers.py` into the project and run it with `--config hexagonal.json` in CI; it exits with 1 on any violation.

## Rules

- Judge dependencies and contents, never folder names: a `domain` folder full of `@Entity` classes is not a domain.
- Ask for the layer mapping when it is not evident; a wrong mapping produces confident nonsense.
- A trade-off the project recorded (for example Spring annotations allowed in the application layer) is reported as
  an exception, not a violation.
- Do not restructure the project unless asked; report with the smallest fix for each finding.

## Red flags — you are about to approve too easily

- "It has `domain`, `application` and `infrastructure` folders" without having looked at a single import.
- The scan passed, so you skipped step 3 (entities, DTOs and static clocks are invisible to it).
- A controller with business rules because "it is only a few lines".
- No guard: the next change can undo everything you checked.
