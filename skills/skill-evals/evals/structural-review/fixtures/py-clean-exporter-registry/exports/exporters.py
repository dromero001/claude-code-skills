"""Export formats. Adding a format means adding an entry to EXPORTERS; callers look it up by name."""

from __future__ import annotations

import csv
import io
import json
from typing import Protocol, Sequence

Row = dict[str, str | int]


class Exporter(Protocol):
    media_type: str

    def render(self, columns: Sequence[str], rows: Sequence[Row]) -> str: ...


class CsvExporter:
    def __init__(self, delimiter: str = ",", media_type: str = "text/csv") -> None:
        self.delimiter = delimiter
        self.media_type = media_type

    def render(self, columns: Sequence[str], rows: Sequence[Row]) -> str:
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=list(columns), delimiter=self.delimiter, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        return out.getvalue()


class JsonExporter:
    media_type = "application/json"

    def render(self, columns: Sequence[str], rows: Sequence[Row]) -> str:
        return json.dumps([{c: r[c] for c in columns} for r in rows], ensure_ascii=False)


class UnknownFormat(ValueError):
    pass


EXPORTERS: dict[str, Exporter] = {
    "csv": CsvExporter(),
    "tsv": CsvExporter(delimiter="\t", media_type="text/tab-separated-values"),
    "json": JsonExporter(),
}


def exporter_for(fmt: str) -> Exporter:
    try:
        return EXPORTERS[fmt.lower()]
    except KeyError:
        raise UnknownFormat(fmt) from None
