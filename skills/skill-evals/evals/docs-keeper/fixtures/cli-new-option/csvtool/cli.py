import argparse
import csv
import sys

from csvtool.stats import column_stats


def main(argv=None):
    parser = argparse.ArgumentParser(prog="csvtool", description="Column statistics for a CSV file.")
    parser.add_argument("file", help="CSV file to read")
    parser.add_argument("--column", required=True, help="column to summarise")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    parser.add_argument("--delimiter", default=",", help="field separator (default: comma)")
    args = parser.parse_args(argv)
    with open(args.file, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter=args.delimiter))
    stats = column_stats(rows, args.column)
    if args.json:
        import json
        print(json.dumps(stats))
    else:
        for key, value in stats.items():
            print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
