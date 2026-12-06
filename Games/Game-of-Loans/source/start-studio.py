"""Open the local Game of Loans recording desk. Python 3 standard library."""
import argparse
import functools
import http.server
from pathlib import Path
import threading
import webbrowser

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lang", choices=("en", "es"), default="en")
    parser.add_argument("--frame", choices=("wide", "portrait", "edit"), default="wide")
    parser.add_argument("--no-browser", action="store_true")
    options = parser.parse_args()
    directory = Path(__file__).resolve().parent
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(directory))
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/stream.html?lang={options.lang}&frame={options.frame}"
        print(f"Game of Loans / Nora\n{url}\nCtrl+C to close / Ctrl+C para salir.", flush=True)
        if not options.no_browser:
            threading.Timer(0.3, webbrowser.open, args=(url,)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
