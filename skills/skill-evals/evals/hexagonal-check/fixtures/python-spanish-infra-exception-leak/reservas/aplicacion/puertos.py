from typing import Protocol

from reservas.dominio.reserva import Reserva


class RepositorioReservas(Protocol):
    def guardar(self, reserva: Reserva) -> None: ...


class Mesas(Protocol):
    def plazas(self, mesa: int) -> int: ...
