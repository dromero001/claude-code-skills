import sqlite3
from http.server import HTTPServer

from reservas.adaptadores.api_http import manejador
from reservas.adaptadores.sqlite_reservas import SqliteReservas
from reservas.aplicacion.crear_reserva import CrearReserva


def main() -> None:
    db = sqlite3.connect("reservas.db", check_same_thread=False)
    store = SqliteReservas(db)
    HTTPServer(("", 8080), manejador(CrearReserva(store, store))).serve_forever()


if __name__ == "__main__":
    main()
