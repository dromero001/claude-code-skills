**Goal:** contacts can be imported from a CSV file.

### 1. Read the CSV
- **Change:** `contacts/csv_reader.py`
- **Tests first:** a row becomes a contact; a row without e-mail is rejected with its line number.
- **Done when:** `pytest contacts/test_csv_reader.py` passes.
- **Depends on:** none

### 2. Save new contacts and count
- **Change:** `contacts/importer.py`; the page shows created and rejected.
- **Tests first:** two rows create two contacts; the counts are shown.
- **Done when:** `pytest contacts/test_importer.py` passes.
- **Depends on:** 1

### 3. Import from Google Contacts
- **Change:** `contacts/google.py`
- **Tests first:** a Google contact becomes a contact.
- **Done when:** `pytest contacts/test_google.py` passes.
- **Depends on:** 2
