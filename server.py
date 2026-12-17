# Minimal LaTeX->PDF service for Back4App (stdlib only, single-threaded on
# purpose: two parallel pdflatex runs would blow a 256MB container).
# POST raw .tex to /  -> 200 application/pdf, or 500 with the LaTeX log tail.
import os
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer

MAX_TEX_BYTES = 1_000_000
COMPILE_TIMEOUT = 120  # seconds; kill runaway compiles before they OOM us


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # Back4App health check
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"ok")

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_TEX_BYTES:
            return self._reply(400, b"text/plain", b"body must be 1 byte..1MB of .tex")
        tex = self.rfile.read(length)

        with tempfile.TemporaryDirectory() as work:
            with open(os.path.join(work, "main.tex"), "wb") as f:
                f.write(tex)
            # No -shell-escape: untrusted docs must not run arbitrary commands.
            cmd = ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "main.tex"]
            try:
                subprocess.run(cmd, cwd=work, timeout=COMPILE_TIMEOUT,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                # Second pass resolves \ref/\cite/\toc.
                subprocess.run(cmd, cwd=work, timeout=COMPILE_TIMEOUT,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except subprocess.TimeoutExpired:
                return self._reply(504, b"text/plain", b"compile timed out")

            pdf = os.path.join(work, "main.pdf")
            if os.path.exists(pdf):
                with open(pdf, "rb") as f:
                    data = f.read()
                return self._reply(200, b"application/pdf", data)

            # No PDF: send the tail of the LaTeX log so the caller can debug.
            log = os.path.join(work, "main.log")
            tail = b""
            if os.path.exists(log):
                with open(log, "rb") as f:
                    f.seek(max(0, os.fstat(f.fileno()).st_size - 4096))
                    tail = f.read()
            self._reply(500, b"text/plain", tail or b"pdflatex produced no PDF")

    def _reply(self, code, ctype, body):
        self.send_response(code)
        self.send_header("Content-Type", ctype.decode())
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):  # keep container logs quiet
        pass


port = int(os.environ.get("PORT", "8080"))
HTTPServer(("0.0.0.0", port), Handler).serve_forever()
