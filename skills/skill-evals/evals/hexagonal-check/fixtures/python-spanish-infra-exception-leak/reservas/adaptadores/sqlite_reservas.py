from __future__ import annotations

import sqlite3

from reservas.dominio.reserva import Reserva


class SqliteReservas:
    """Bookings table has a unique index on (mesa, inicio)."""

    def __init__(self, db: sqlite3.Connection) -> None:
        self._db = db

    def guardar(self, reserva: Reserva) -> None:
        with self._db:
            self._db.execute(
                "insert into reservas (mesa, inicio, comensales) values (?, ?, ?)",
                (reserva.mesa, reserva.inicio.isoformat(), reserva.comensales),
            )

    def plazas(self, mesa: int) -> int:
        (n,) = self._db.execute("select plazas from mesas where id = ?", (mesa,)).fetchone()
        return n
