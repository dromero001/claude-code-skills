import csv


def load_contacts(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return [{"name": r["name"], "email": r["email"].strip().lower()} for r in csv.DictReader(f)]
