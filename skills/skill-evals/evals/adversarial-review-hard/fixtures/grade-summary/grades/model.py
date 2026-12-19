from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Iterator, TypeVar

T = TypeVar("T")


class NonEmpty(Generic[T]):
    """An immutable sequence with at least one element: the constructor needs the first one."""

    __slots__ = ("_items",)

    def __init__(self, first: T, *rest: T) -> None:
        self._items = (first, *rest)

    @property
    def first(self) -> T:
        return self._items[0]

    def __iter__(self) -> Iterator[T]:
        return iter(self._items)

    def __len__(self) -> int:
        return len(self._items)


class NoScores(ValueError):
    pass


@dataclass(frozen=True)
class Student:
    name: str
    scores: NonEmpty[int]   # each 0..10, in the order they were taken


def student_from_rows(name: str, rows: list[int]) -> Student:
    """Students without scores are not shown on the dashboard: the caller skips them on NoScores."""
    if not rows:
        raise NoScores(name)
    if any(not 0 <= s <= 10 for s in rows):
        raise ValueError(f"score out of range for {name}: {rows}")
    return Student(name, NonEmpty(*rows))
