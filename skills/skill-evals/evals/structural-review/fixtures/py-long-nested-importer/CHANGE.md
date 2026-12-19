# Change: validate supplier price lists before importing them

Supplier CSV rows are now validated (SKU format, price, currency, stock) and the import reports every
rejected row with its reason instead of stopping at the first bad one.

Files: `catalog/importer.py`.
