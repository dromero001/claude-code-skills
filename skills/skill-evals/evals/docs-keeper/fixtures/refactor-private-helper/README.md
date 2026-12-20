# acme-csv

A tiny CSV reader for Kotlin.

```kotlin
val rows = CsvReader(separator = ';').read(text)
```

Quoted fields may contain the separator. See [docs/architecture.md](docs/architecture.md) for how it is built.
