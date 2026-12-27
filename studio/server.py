from portable import APP,GAMES
import engine, measured
import socket, hashlib
import sys, secrets, threading, json
from engine import (
    BASE,
    current,
    save,
    inspect,
    import_pack,
    artifact,
    LOCK,
    must,
    serial,
    unique,
    CARS,
    TRACKS,
    KITS,
    TAGS,
    COUNTRIES,
    BODIES,
    GRID_SIZES, GRADES, RT, STOCK, stock_pace, read_cfg, seed,
)
import http.server, mimetypes, subprocess, webbrowser, urllib.request, urllib.error
from urllib.parse import urlparse

TEST = "--test" in sys.argv
# Separate extracted copies must never serve one another's drafts or UI.
INSTANCE = hashlib.sha256(str(APP).casefold().encode()).hexdigest()
SERVICE = 'gt99lab-rc9-event-studio-' + INSTANCE
PORT = 47962 if TEST else 30000 + int(INSTANCE[:8], 16) % 16000

class StudioServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

if TEST:
    import engine

    engine.DRAFT = (
        BASE / "test-artifacts" / ("workspace-" + secrets.token_hex(6) + ".json")
    )
    engine.BACKUPS = engine.DRAFT.parent / "backups"
    engine.BACKUPS.mkdir(exist_ok=True, parents=True)
URL = f"http://127.0.0.1:{PORT}"
token = secrets.token_hex(24)
process = None


def status():
    if process is None:
        return {"state": "idle"}
    code = process.poll()
    if code is None:
        return {"state": "running"}
    return {
        "state": "stopped",
        "code": code,
        "message": process.stderr.read().decode(errors="replace")[-400:]
        if code
        else "",
    }


def api(path, d):
    global process
    if path in ("grid-start","grid-status","grid-cancel"):
        return measured.job_api(path,d,KITS)
    if path == "state":
        return current()
    if path == "library":
        cfg = read_cfg((RT / "game.cfg").read_bytes())
        return dict(
            cars=CARS,
            tracks=TRACKS,
            kits=KITS+measured.library(), expanded=measured.ext.wire(),
            catalogue=dict(models=len(measured.DB["models"]),converted=sum(bool(m["body"]) for m in measured.DB["models"].values()),fixed=len(KITS),fits=len(measured.library())+len(measured.ext.BY_ID)) ,
            compounds={key: description for key,(description,_) in GRADES.items()},
            tags=TAGS,
            countries=COUNTRIES,
            bodies=BODIES,
            gridSizes=GRID_SIZES,
            stockPace=stock_pace(STOCK),
            startingCredits=dict(default=seed.DEFAULT, maximum=seed.LIMIT),
            defaults={key:cfg.get(key, "unknown")
                      for key in ("physics","league-physics")},
            packMenus=True,
            rmEntry=True,
            fittedRivals=True, gt1Rivals=True,
        )
    if path == "save":
        return save(d)
    if path == "inspect":
        return inspect(d)
    if path in ("compatibility","adapt"):
        import compatibility
        return compatibility.review(d,path=="adapt")
    if path == "import":
        p=engine.editable(d['text'])
        from engine import shape
        shape(p)
        import compatibility
        compatibility.strict(p)
        if path == 'import':
            new=measured.portable(p,KITS,d.get('verify')is True)
            pack=import_pack(d['text'])
            return dict(pack=pack,added=new) if d.get('verify')is True else pack
    if path == "player-export":
        from player_export import compile_player
        return compile_player(d["pack"])
    if path == "prepare":
        return artifact(d["packs"], d.get("settings"), d.get("startingCredits", seed.DEFAULT))
    if path == "status":
        return status()
    if path == "launch":
        must(not TEST, "Game launch disabled during UI tests")
        from runner import run

        with LOCK:
            must(
                process is None or process.poll() is not None,
                "A test is already running.",
            )
            run(d["token"], True)
            process = subprocess.Popen(
                [sys.executable, "-I", "-B", str(APP / "studio/main.py"), "--play", d["token"]],
                cwd=BASE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            return {"state": "running"}
    raise ValueError("Unknown action")


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, data, kind="application/json", code=200):
        if not isinstance(data, bytes):
            data = json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'",
        )
        self.end_headers()
        try:
            self.wfile.write(data)
        except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
            pass

    def do_GET(self):
        if self.headers.get("Host") != URL[7:]:
            return self.send({}, code=403)
        path = urlparse(self.path).path
        if path == "/health":
            return self.send({"service": SERVICE})
        root = APP / "dist"
        f = (root / ("index.html" if path == "/" else path[1:])).resolve()
        if not f.is_relative_to(root) or not f.is_file():
            return self.send({}, code=404)
        data = (
            f.read_bytes().replace(b"__LOCAL_TOKEN__", token.encode())
            if f.suffix == ".html"
            else f.read_bytes()
        )
        if f.name=='index.html':
            track=engine.local_track()
            prize=engine.local_prize()
            data=data.replace(b'__SOURCES__',','.join(GAMES).encode()).replace(b'__TRACK__',track.encode()).replace(b'__PRIZE__',prize.encode())
        self.send(
            data,
            {
                ".js": "text/javascript",
                ".css": "text/css",
                ".html": "text/html; charset=utf-8",
            }.get(f.suffix, mimetypes.guess_type(f)[0] or "application/octet-stream"),
        )

    def do_POST(self):
        if (
            self.headers.get("Host") != URL[7:]
            or self.headers.get("Origin") != URL
            or self.headers.get("X-Editor") != token
        ):
            return self.send({}, code=403)
        try:
            n = int(self.headers["Content-Length"])
            must(0 < n < 8000000, "Invalid request size")
            body = json.loads(self.rfile.read(n), object_pairs_hook=unique)
            if TEST and self.path == "/api/test-stop":
                threading.Thread(target=self.server.shutdown).start()
                result = {"stopped": True}
            else:
                result = api(self.path.removeprefix("/api/"), body)
        except Exception as exc:
            return self.send({"error": str(exc) or "Invalid data"}, code=400)
        self.send(result)


def main():
    background = "--no-browser" in sys.argv
    try:
        httpd = StudioServer(("127.0.0.1", PORT), Handler)
    except OSError:
        if TEST:
            raise
        with urllib.request.urlopen(URL + "/health", timeout=2) as r:
            must(json.load(r).get("service") == SERVICE, "Port in use")
        if not background:
            webbrowser.open(URL)
        return
    print(
        "GT99LAB Event Studio  -  "
        + URL
        + "\nKeep this window open while editing. Ctrl+C closes the editor service.",
        flush=True,
    )
    if not background:
        webbrowser.open(URL)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
