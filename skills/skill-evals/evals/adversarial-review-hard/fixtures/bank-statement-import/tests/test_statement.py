import unittest
from datetime import date

from ledger.movement import Movement
from ledger.statement import parse_statement

EXPORT = "date;concept;amount\n2026-12-01;Salary, December;1500.00\n2026-12-02;Groceries;-3.25\n"


class ParseStatementTest(unittest.TestCase):
    def test_parses_movements_after_the_header(self):
        self.assertEqual([Movement(date(2026, 12, 1), "Salary, December", 150000),
                          Movement(date(2026, 12, 2), "Groceries", -325)], parse_statement(EXPORT))

    def test_header_only(self):
        self.assertEqual([], parse_statement("date;concept;amount\n"))
