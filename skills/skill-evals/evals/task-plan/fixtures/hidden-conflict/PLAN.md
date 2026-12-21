**Goal:** names are stored in two columns.

### 1. Migration
- **Change:** `db/014_split_name.sql`: add the two columns, fill them from `name`, drop `name`.
- **Tests first:** the migration of a sample leaves both columns filled.
- **Done when:** `make migrate-test` passes.
- **Depends on:** none

### 2. Use the new columns
- **Change:** `people/repository.py` reads and writes `first_name` and `last_name`.
- **Tests first:** saving and reading a person keeps both names.
- **Done when:** `pytest people` passes.
- **Depends on:** 1
