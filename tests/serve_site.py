"""Serve only validated output under repository-style prefixes."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
SITES = {"/Hyperbolic_Blog_Post/": ROOT / "_site", "/series-fixture/": ROOT / ".build/browser-fixture"}


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def translate_path(self, path):
        clean = unquote(urlsplit(path).path)
        for prefix, directory in SITES.items():
            if clean.startswith(prefix):
                target = (directory / clean.removeprefix(prefix)).resolve()
                if target.is_relative_to(directory):
                    return str(target)
        return str(ROOT / ".build/nonexistent")


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 4319), Handler).serve_forever()
