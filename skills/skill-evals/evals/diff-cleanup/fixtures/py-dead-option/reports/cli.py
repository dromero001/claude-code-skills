from reports.export import export


def main(rows):
    export(rows, "report.csv", ".")
