# Change: TSV export

Some customers' spreadsheets mangle commas in product names; they asked for tab-separated files.
`CsvExporter` takes the delimiter as a parameter and `tsv` is registered with a tab.

Files: `exports/exporters.py`, `tests/test_exporters.py`.
