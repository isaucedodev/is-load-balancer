import os
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler

port = int(sys.argv[1])

directory = f"server{port}"
os.makedirs(directory, exist_ok=True)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs, directory=directory)

    def do_GET(self):
        if self.path == "/health-check":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
        else:
            super().do_GET()


print(f"Serving files from ./{directory}/ on port {port}")
HTTPServer(("0.0.0.0", port), Handler).serve_forever()
