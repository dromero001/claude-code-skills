from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


class ReservaDuplicada(Exception):
    """The table is already booked for that time."""


class AforoSuperado(Exception):
    """More guests than the table seats."""


@dataclass(frozen=True)
class Reserva:
    mesa: int
    inicio: datetime
    comensales: int
    plazas_mesa: int

    def __post_init__(self) -> None:
        if self.comensales > self.plazas_mesa:
            raise AforoSuperado(f"table {self.mesa} seats {self.plazas_mesa}")
