# Change: tidy up the field splitting

Renames the private `parseLine` to `splitFields` and pulls the repeated "take the buffer and clear it"
into a small private extension. No change in behaviour; the existing tests pass unchanged.

Files: `src/main/kotlin/com/acme/csv/CsvReader.kt`.
