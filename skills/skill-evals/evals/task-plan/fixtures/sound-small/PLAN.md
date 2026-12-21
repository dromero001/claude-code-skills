**Goal:** the profile shows the last login.
**Source:** SPEC.md
**Out of scope:** a history of logins.

### 1. `last_login` in the API
- **Change:** `api/profile.py` returns `last_login`, which the `users` table already stores.
- **Tests first:** a user with a login gets its ISO date; a user without logins gets `null`.
- **Done when:** `pytest api/test_profile.py` passes.
- **Depends on:** none

### 2. Show it in the profile
- **Change:** `web/profile.ts`
- **Tests first:** a date is shown in the user's format; `null` shows "never".
- **Done when:** `npm test -- profile` passes.
- **Depends on:** 1
