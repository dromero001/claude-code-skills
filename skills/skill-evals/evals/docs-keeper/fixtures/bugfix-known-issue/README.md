# contacts-import

Imports a contacts CSV (columns `name` and `email`) into the mailing list.

> 🇪🇸 [LEEME.md](LEEME.md)

## Usage

`python -m contacts_import contacts.csv`

## Known issues

- Files saved by Excel as "CSV UTF-8" start with a byte order mark (BOM); the import then fails with
  `KeyError: 'name'`. Workaround: save the file again as plain "CSV" or remove the BOM.
- Very large files (over 1 million rows) are loaded into memory at once.
