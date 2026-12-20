# Change: accept CSV files that start with a byte order mark

fix: files saved by Excel as "CSV UTF-8" begin with a BOM, so the first column was read as
`\ufeffname` and the import failed with `KeyError: 'name'`. The loader now opens files with the
`utf-8-sig` encoding, which drops the BOM when there is one. Regression test added.

Files: `contacts_import/loader.py`, `tests/test_loader.py`.
