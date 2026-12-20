# Change: read files with another field separator

Spreadsheets exported with a Spanish locale use `;` between fields. `csvtool` gets a `--delimiter`
option (default `,`) that is passed to the CSV reader.

Files: `csvtool/cli.py`, `tests/test_cli.py`.
