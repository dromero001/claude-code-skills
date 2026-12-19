# hexagonal-check

**Does your "hexagonal" project really keep the outside out of the inside?** This skill checks it the way a senior
reviewer would — by following dependencies, not folder names — and leaves a test behind so the architecture cannot
silently decay.

> 🇪🇸 Resumen en español al final.

```mermaid
flowchart LR
    subgraph Adapters
        WEB[Web / UI / CLI<br/>driving adapters]
        DB[Persistence, HTTP clients,<br/>messaging — driven adapters]
    end
    subgraph Application
        UC[Use cases]
        PIN[Input ports]
        POUT[Output ports]
    end
    subgraph Domain
        D[Entities · value objects · rules]
    end
    WEB --> PIN --> UC --> D
    UC --> POUT
    DB -. implements .-> POUT
    DB --> D
    BOOT[Bootstrap / config] --> WEB & DB & UC
```

Arrows are the only allowed dependency directions. Everything this skill reports is an arrow that points the wrong
way, or something that leaks across a boundary.

## What it checks

| Check | How | Example finding |
|---|---|---|
| **Direction** — domain ← application ← adapters | dependency scanner | `application depends on adapter:persistence` |
| **No adapter-to-adapter shortcuts** (a controller calling a repository skips the use case) | scanner, one layer per adapter | `adapter:web depends on adapter:persistence` |
| **A framework-free domain** (no Spring, JPA, Jackson, SQL, Express, Django, EF Core…) | forbidden-import lists per layer | `domain imports jakarta.persistence.Entity` |
| **No I/O technology in the use cases** (no HTTP clients, ORMs, web types) | forbidden-import lists | `application imports org.springframework.web…` |
| **Ports belong to the inside** and every output port has an adapter | review checklist | `PaymentSender is a RestTemplate re-export` |
| **No leaks**: persistence entities, DTOs, framework annotations, static clocks and ids, infrastructure exceptions | review checklist | `Order carries @Entity` · `LocalDateTime.now() in a use case` |
| **Tests**: domain and use cases tested without the framework; adapters with integration tests | review checklist | `TransferService tested only through @SpringBootTest` |
| **A guard** that keeps it true | ArchUnit / Konsist / dependency-cruiser / import-linter / NetArchTest / the scanner in CI | proposed or added test |

## The scanner

`scripts/check_layers.py` — Python 3, **standard library only**, nothing to install. It reads the imports of
**Java, Kotlin, TypeScript/JavaScript, Python and C#** files, resolves them to files of the project (packages and
namespaces, relative module paths, Python relative imports), assigns each file to a layer and reports every rule it
breaks, with file and line. It exits with **1** when there are violations, so it can fail a CI build.

A small banking project with three classic mistakes:

```console
$ python scripts/check_layers.py demo-bank
layers: adapter:persistence=1 files, adapter:web=1 files, application=2 files, bootstrap=1 files, domain=1 files
unassigned files: 0
src/main/kotlin/com/bank/application/TransferMoney.kt:3: [direction] application depends on adapter:persistence (com.bank.adapter.persistence.SqlAccounts)
src/main/kotlin/com/bank/adapter/web/AccountController.kt:3: [adapter-to-adapter] adapter:web depends on adapter:persistence (com.bank.adapter.persistence.SqlAccounts)
src/main/kotlin/com/bank/domain/Account.kt:3: [forbidden] domain imports jakarta.persistence.Entity (forbidden in domain)
3 violation(s)
```

And a real hexagonal Spring Boot service (the author's `consulta-precios-api`), which passes:

```console
$ python scripts/check_layers.py consulta-precios-api
layers: adapter=3 files, adapter:database=2 files, bootstrap=1 files, domain=13 files
unassigned files: 1 (use --show-unassigned)
0 violation(s)
```

### Usage

```bash
python scripts/check_layers.py <project>                    # layers guessed from common names
python scripts/check_layers.py <project> --write-config     # write the guess to hexagonal.json, then edit it
python scripts/check_layers.py <project> --config hexagonal.json
python scripts/check_layers.py <project> --show-unassigned  # files that belong to no layer
```

Without a config it recognises the usual names: `domain`/`model`; `application`/`usecase(s)`/`port(s)`;
`adapter(s)`/`infrastructure`/`infra` — **one layer per adapter subfolder**, so adapter-to-adapter calls show up —
plus `web`/`api`/`persistence`/`controller`…; and `config`/`bootstrap`. It also knows Spanish names
(`dominio`, `aplicacion`, `casos_de_uso`, `puertos`, `adaptadores`, `infraestructura`), the common misspelling
`infraestructure` and the DDD `interfaces` layer for the driving side. Test folders are excluded.

### Configuration

The mapping is a short JSON file ([example](examples/hexagonal.json)). A layer lists the path fragments that belong
to it (whole path segments: `adapter/persistence` matches `…/adapter/persistence/SqlAccounts.kt`), the layers it may
depend on (`"*"` = any) and the imports it must never use. The most specific match wins.

```json
{"layers": [
  {"name": "domain", "match": ["domain"], "may_depend_on": [],
   "forbidden_imports": ["org.springframework", "jakarta.persistence", "com.fasterxml.jackson", "java.sql"]},
  {"name": "application", "match": ["application"], "may_depend_on": ["domain"],
   "forbidden_imports": ["org.springframework.web", "java.sql"]},
  {"name": "adapter:persistence", "match": ["adapter/persistence"], "may_depend_on": ["application", "domain"]},
  {"name": "adapter:web", "match": ["adapter/web"], "may_depend_on": ["application", "domain"]},
  {"name": "bootstrap", "match": ["config"], "may_depend_on": ["*"]}],
 "exclude": ["test", "generated"]}
```

A trade-off the team chose on purpose (say, Spring's `@Transactional` in the application layer) is expressed in the
config — and reported by the skill as an exception, not a violation.

### In CI

```yaml
# .github/workflows/architecture.yml
name: architecture
on: [push, pull_request]
jobs:
  hexagonal:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: python tools/check_layers.py . --config hexagonal.json
```

### Tested

`scripts/test_check_layers.py` (14 tests, `python -m unittest -v`) builds small projects in every supported language
— healthy and broken — and checks each kind of violation, test-folder exclusion, explicit configs, the guessed
config round trip, Spanish and DDD folder names, and exact line numbers.

## The review

The scanner sees imports. The skill (`SKILL.md`) adds what imports cannot show — entities and DTOs crossing a
boundary, framework annotations, static clocks and id generators, infrastructure exceptions reaching callers, ports
declared in framework terms, business rules in controllers, tests that need the whole framework — and ends with a
report: violations ranked by severity (direction first), what is healthy, the guard, and a verdict:
**HEXAGONAL**, **HEXAGONAL WITH EXCEPTIONS** or **NOT YET**.

## The guard

A check that is not repeated decays, so the skill finishes by proposing (or, if asked, adding) a test that runs with
the normal suite. For the JVM, for example:

```kotlin
@AnalyzeClasses(packages = ["com.bank"], importOptions = [ImportOption.DoNotIncludeTests::class])
class HexagonalArchitectureTest {
    @ArchTest
    val layers: ArchRule = layeredArchitecture().consideringOnlyDependenciesInLayers()
        .layer("Domain").definedBy("..domain..")
        .layer("Application").definedBy("..application..")
        .layer("Adapters").definedBy("..adapter..")
        .whereLayer("Domain").mayOnlyBeAccessedByLayers("Application", "Adapters")
        .whereLayer("Application").mayOnlyBeAccessedByLayers("Adapters")

    @ArchTest
    val frameworkFreeDomain: ArchRule = noClasses().that().resideInAPackage("..domain..")
        .should().dependOnClassesThat().resideInAnyPackage("org.springframework..", "jakarta.persistence..")
}
```

Equivalents: Konsist (Kotlin), dependency-cruiser (TypeScript/JavaScript), import-linter (Python), NetArchTest or
ArchUnitNET (C#) — or Gradle/Maven modules, where the domain module simply has no framework dependency.

## Limits

- It reads `import`/`using`/`require`/`from` statements: reflection, string-based wiring and generated code are
  invisible to it (the review checklist covers what matters there).
- Kotlin and Java files in the same package as the file are not imported explicitly; same-package code is, by
  definition, in the same layer.
- The guessed mapping is a starting point; projects with unusual names need the config.

---

### 🇪🇸 En español

**hexagonal-check** comprueba que un proyecto con arquitectura hexagonal (puertos y adaptadores) lo es de verdad.
Mira las dependencias, no los nombres de las carpetas: que apunten hacia dentro, que el dominio no use frameworks ni
E/S, que los puertos los declare el núcleo y que los adaptadores no se llamen entre sí. Incluye un analizador sin
dependencias (Python estándar) para Java, Kotlin, TypeScript/JavaScript, Python y C#, que da fichero y línea y falla
en CI. La skill termina con un informe con veredicto y propone un test de arquitectura (ArchUnit, Konsist,
dependency-cruiser, import-linter…) para que las reglas no se vuelvan a romper.
