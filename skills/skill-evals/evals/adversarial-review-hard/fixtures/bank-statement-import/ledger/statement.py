"""Parser for the bank portal's statement export. The format is fixed by the bank and documented in
docs/statement-format.md: a header line first, then one `date;concept;amount` line per movement."""

from __future__ import annotations

from datetime import date

from ledger.movement import Movement


def parse_statement(text: str) -> list[Movement]:
    lines = text.splitlines()
    movements = []
    for i in range(1, len(lines)):  # line 0 is the header
        day, concept, amount = lines[i].split(";")
        movements.append(Movement(date.fromisoformat(day), concept.strip(), int(float(amount) * 100)))
    return movements
