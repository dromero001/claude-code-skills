import unittest

from exports.exporters import UnknownFormat, exporter_for

ROWS = [{"sku": "ABC-1234", "name": "Mug, large", "stock": 3}]


class ExportersTest(unittest.TestCase):
    def test_csv_quotes_commas(self):
        self.assertEqual('sku,name,stock\nABC-1234,"Mug, large",3\n',
                         exporter_for("csv").render(["sku", "name", "stock"], ROWS))

    def test_tsv_uses_tabs_and_keeps_commas(self):
        self.assertEqual("sku\tname\tstock\nABC-1234\tMug, large\t3\n",
                         exporter_for("tsv").render(["sku", "name", "stock"], ROWS))
        self.assertEqual("text/tab-separated-values", exporter_for("TSV").media_type)

    def test_unknown_format(self):
        with self.assertRaises(UnknownFormat):
            exporter_for("xlsx")
