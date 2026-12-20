from http.server import BaseHTTPRequestHandler, HTTPServer

from payments.charges import create_charge

HEALTH_PATH = "/healthz"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == HEALTH_PATH:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/charges":
            create_charge(self.rfile.read(int(self.headers["Content-Length"])))
            self.send_response(201)
            self.end_headers()


def serve(port=8080):
    HTTPServer(("", port), Handler).serve_forever()
