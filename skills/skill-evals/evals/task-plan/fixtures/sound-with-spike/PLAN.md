**Goal:** the daily report arrives in the chat.
**Source:** SPEC.md

### 1. Find out whether the chat API accepts files
- **Change:** `docs/notes/chat-api.md` with the answer and the size limit; no product code.
- **Tests first:** none (research).
- **Done when:** the note has the answer of a real call: `curl` command and response.
- **Depends on:** none

### 2. Send the report
- **Change:** `report/chat.py`: as a file, or as a link to the report if task 1 says files are not accepted.
- **Tests first:** the message carries the report of the day; a refused call raises an error.
- **Done when:** `pytest report/test_chat.py` passes and the report of a test day is seen in the test channel.
- **Depends on:** 1

### 3. Stop the e-mail
- **Change:** remove `report/mail.py` and its schedule.
- **Tests first:** the daily job sends no e-mail.
- **Done when:** `pytest report` passes.
- **Depends on:** 2
