# Statement export format (bank portal, "Export movements")

- UTF-8 text, no BOM, lines separated by `\n`.
- **The first line is always the header** `date;concept;amount`; it is present even when there are no
  movements.
- One movement per line after it: `YYYY-MM-DD;concept;amount`.
- The separator is `;`. The portal replaces any `;` inside a concept with `,`, so a line always has exactly
  three fields.
- `amount` uses `.` as decimal separator, always has two decimals, and is negative for charges:
  `-12.30`, `1500.00`.
- The file ends with a single `\n`; there are no blank lines.
