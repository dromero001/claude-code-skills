import tempfile
import unittest
from pathlib import Path

from contacts_import.loader import load_contacts


class LoaderTest(unittest.TestCase):
    def test_lower_cases_emails(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "c.csv"
            f.write_text("name,email\nAna,ANA@X.ES\n", encoding="utf-8")
            self.assertEqual(load_contacts(f)[0]["email"], "ana@x.es")

    def test_reads_files_saved_by_excel_with_a_byte_order_mark(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "c.csv"
            f.write_text("name,email\nAna,ana@x.es\n", encoding="utf-8-sig")
            self.assertEqual(load_contacts(f)[0]["name"], "Ana")
