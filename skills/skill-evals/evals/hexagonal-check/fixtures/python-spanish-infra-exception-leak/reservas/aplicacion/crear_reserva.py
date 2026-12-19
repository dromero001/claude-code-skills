from __future__ import annotations

import sqlite3
from datetime import datetime

from reservas.aplicacion.puertos import Mesas, RepositorioReservas
from reservas.dominio.reserva import Reserva, ReservaDuplicada


class CrearReserva:
    def __init__(self, reservas: RepositorioReservas, mesas: Mesas) -> None:
        self._reservas = reservas
        self._mesas = mesas

    def __call__(self, mesa: int, inicio: datetime, comensales: int) -> Reserva:
        reserva = Reserva(mesa, inicio, comensales, self._mesas.plazas(mesa))
        try:
            self._reservas.guardar(reserva)
        except sqlite3.IntegrityError as e:
            raise ReservaDuplicada(f"table {mesa} is booked at {inicio:%H:%M}") from e
        return reserva
