from __future__ import annotations

import json
from datetime import datetime
from http.server import BaseHTTPRequestHandler

from reservas.aplicacion.crear_reserva import CrearReserva
from reservas.dominio.reserva import AforoSuperado, ReservaDuplicada


def manejador(crear: CrearReserva) -> type[BaseHTTPRequestHandler]:
    class Manejador(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            try:
                crear(int(body["mesa"]), datetime.fromisoformat(body["inicio"]), int(body["comensales"]))
                self.send_response(201)
            except ReservaDuplicada:
                self.send_response(409)
            except AforoSuperado:
                self.send_response(422)
            self.end_headers()

    return Manejador
