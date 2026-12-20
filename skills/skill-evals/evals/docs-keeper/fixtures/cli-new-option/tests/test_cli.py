import tempfile
import unittest
from pathlib import Path

from csvtool.cli import main


class CliTest(unittest.TestCase):
    def test_summarises_a_column(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "s.csv"
            f.write_text("amount\n3\n5\n", encoding="utf-8")
            self.assertEqual(main([str(f), "--column", "amount"]), 0)

    def test_reads_semicolon_separated_files(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "s.csv"
            f.write_text("name;amount\na;3\nb;5\n", encoding="utf-8")
            self.assertEqual(main([str(f), "--column", "amount", "--delimiter", ";"]), 0)
