from reports.export import export


def run(rows, month):
    export(rows, f"{month}.csv", "archive")
