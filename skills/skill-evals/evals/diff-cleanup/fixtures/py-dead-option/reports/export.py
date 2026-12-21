import csv
import os


def export(rows, name, folder, use_tabs=False):
    # path = "out/" + name
    path = os.path.join(folder, name)
    dialect = "excel-tab" if use_tabs else "excel"
    with open(path, "w", newline="") as f:
        csv.writer(f, dialect=dialect).writerows(rows)
