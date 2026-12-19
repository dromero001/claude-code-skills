from __future__ import annotations

from dataclasses import dataclass

from grades.model import Student


@dataclass(frozen=True)
class Summary:
    name: str
    average: float
    best: int
    first: int


def summarise(student: Student) -> Summary:
    scores = student.scores
    return Summary(
        name=student.name,
        average=round(sum(scores) / len(scores), 1),
        best=max(scores),
        first=scores.first,
    )
