"""Review player for the AI video editor workspace.

Claude renders a cut, registers it as a version, you watch it in the browser,
click any frame and leave a note. "Send to Claude" marks the notes submitted;
Claude reads them with `pending`, applies them in one pass, renders the next
version and marks them applied. Approve when happy; export.py does the rest.

State lives in <workspace>/review/<project>/state.json. Nothing is copied:
each version points at a rendered file (render each version to its own name,
e.g. edit/v2.mp4, so older versions stay playable).

Commands (run from anywhere; --workspace defaults to the current folder):
    python review.py serve [--port 4747]
    python review.py add-version <project> <video> [--edl edit/edl.json] [--summary "..."]
    python review.py pending <project>          # submitted notes, mapped to source time + words
    python review.py applied <project> <id> [<id> ...] --version N
    python review.py status <project>
    python review.py list
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import sys
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

HERE = Path(__file__).resolve().parent
PLAYER = HERE.parent / "player" / "index.html"


# ---------- state -----------------------------------------------------------

def ws_root(arg: str | None) -> Path:
    return Path(arg or os.getcwd()).resolve()


def proj_dir(ws: Path, project: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9._-]+", project):
        sys.exit(f"bad project name: {project!r} (letters, digits, . _ - only)")
    return ws / "review" / project


def load(ws: Path, project: str) -> dict:
    p = proj_dir(ws, project) / "state.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"project": project, "versions": [], "notes": [], "approved": None}


def save(ws: Path, project: str, st: dict) -> None:
    d = proj_dir(ws, project)
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / "state.json.tmp"
    tmp.write_text(json.dumps(st, indent=2), encoding="utf-8")
    tmp.replace(d / "state.json")


def projects(ws: Path) -> list[str]:
    r = ws / "review"
    return sorted(p.name for p in r.iterdir() if (p / "state.json").exists()) if r.exists() else []


def read_rules(ws: Path) -> str:
    p = ws / "rules.md"
    return p.read_text(encoding="utf-8") if p.exists() else ""


# ---------- output time -> source time --------------------------------------

def map_time(ws: Path, version: dict, t: float) -> dict | None:
    """Map an output-timeline time to (source, source time, words nearby) via the EDL."""
    edl_path = version.get("edl")
    if not edl_path:
        return None
    edl_file = (ws / edl_path) if not Path(edl_path).is_absolute() else Path(edl_path)
    if not edl_file.exists():
        return None
    edl = json.loads(edl_file.read_text(encoding="utf-8"))
    off = 0.0
    for i, r in enumerate(edl.get("ranges", [])):
        dur = float(r["end"]) - float(r["start"])
        if t < off + dur or i == len(edl["ranges"]) - 1:
            src_t = float(r["start"]) + (t - off)
            out = {"segment": i, "source": r["source"], "source_time": round(src_t, 2),
                   "segment_out": [round(off, 2), round(off + dur, 2)], "beat": r.get("beat")}
            tr = edl_file.parent / "transcripts" / f"{r['source']}.json"
            if tr.exists():
                words = [w for w in json.loads(tr.read_text(encoding="utf-8")).get("words", [])
                         if w.get("type") == "word" and src_t - 2.0 <= w["start"] <= src_t + 2.0]
                out["words"] = " ".join(
                    (f"[{w['text']}]" if w["start"] <= src_t <= w["end"] + 0.15 else w["text"])
                    for w in words)
            return out
        off += dur
    return None


# ---------- CLI commands ----------------------------------------------------

def cmd_add_version(a) -> None:
    ws = ws_root(a.workspace)
    st = load(ws, a.project)
    video = Path(a.video).resolve()
    if not video.exists():
        sys.exit(f"no such file: {video}")
    n = len(st["versions"]) + 1
    rel = lambda p: os.path.relpath(p, ws).replace("\\", "/") if p else None  # noqa: E731
    edl = Path(a.edl).resolve() if a.edl else None
    st["versions"].append({"v": n, "file": rel(video), "edl": rel(edl), "summary": a.summary or "",
                           "at": time.strftime("%Y-%m-%d %H:%M")})
    st["approved"] = None
    save(ws, a.project, st)
    print(f"{a.project}: added v{n} -> {rel(video)}")


def cmd_pending(a) -> None:
    ws = ws_root(a.workspace)
    st = load(ws, a.project)
    notes = [n for n in st["notes"] if n["status"] == "submitted"]
    if not notes:
        print("no submitted notes")
        return
    vers = {v["v"]: v for v in st["versions"]}
    print(f"# {len(notes)} submitted note(s) for {a.project}\n")
    for n in sorted(notes, key=lambda x: (x["v"], x["t"])):
        print(f"- id={n['id']}  v{n['v']} @ {n['t']:.2f}s  [{n.get('tag', 'note')}]  {n['text']}")
        m = map_time(ws, vers.get(n["v"], {}), n["t"])
        if m:
            print(f"    source {m['source']} @ {m['source_time']}s  (segment {m['segment']}, "
                  f"out {m['segment_out'][0]}-{m['segment_out'][1]}s, beat {m.get('beat')})")
            if m.get("words"):
                print(f"    words: {m['words']}")
    n_rules = sum(1 for ln in read_rules(ws).splitlines() if ln.lstrip().startswith("- "))
    if n_rules:
        print(f"\n(rules.md has {n_rules} standing rule(s); read it before editing)")


def cmd_applied(a) -> None:
    ws = ws_root(a.workspace)
    st = load(ws, a.project)
    ids = set(a.ids)
    hit = 0
    for n in st["notes"]:
        if n["id"] in ids:
            n["status"] = "applied"
            n["applied_in"] = a.version
            hit += 1
    save(ws, a.project, st)
    print(f"marked {hit} note(s) applied in v{a.version}")


def cmd_status(a) -> None:
    ws = ws_root(a.workspace)
    st = load(ws, a.project)
    print(json.dumps({k: st[k] for k in ("versions", "approved")}, indent=2))
    c = {}
    for n in st["notes"]:
        c[n["status"]] = c.get(n["status"], 0) + 1
    print("notes:", c or "none")


def cmd_list(a) -> None:
    for p in projects(ws_root(a.workspace)):
        st = load(ws_root(a.workspace), p)
        print(f"{p}: {len(st['versions'])} version(s), approved={bool(st['approved'])}")


# ---------- HTTP server -----------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    ws: Path

    def log_message(self, *args):  # quiet
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):  # noqa: N802
        u = urlparse(self.path)
        parts = [unquote(p) for p in u.path.strip("/").split("/") if p]
        if not parts:
            body = PLAYER.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif parts == ["api", "projects"]:
            self._json({"projects": projects(self.ws), "rules": read_rules(self.ws)})
        elif len(parts) == 3 and parts[:2] == ["api", "state"]:
            self._json(load(self.ws, parts[2]))
        elif len(parts) == 4 and parts[0] == "media":
            st = load(self.ws, parts[1])
            v = next((x for x in st["versions"] if str(x["v"]) == parts[2]), None)
            if not v:
                return self.send_error(404)
            f = Path(v["file"]) if Path(v["file"]).is_absolute() else self.ws / v["file"]
            self._file(f)
        else:
            self.send_error(404)

    def _file(self, f: Path):
        if not f.exists():
            return self.send_error(404, "rendered file is gone")
        size = f.stat().st_size
        ctype = mimetypes.guess_type(f.name)[0] or "video/mp4"
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        if rng and (m := re.match(r"bytes=(\d*)-(\d*)", rng)):
            if m.group(1):
                start = int(m.group(1))
                if m.group(2):
                    end = min(int(m.group(2)), size - 1)
            elif m.group(2):
                start = max(0, size - int(m.group(2)))
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        length = end - start + 1
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            with f.open("rb") as fh:
                fh.seek(start)
                left = length
                while left > 0:
                    chunk = fh.read(min(1 << 20, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
            pass

    def do_POST(self):  # noqa: N802
        parts = [unquote(p) for p in urlparse(self.path).path.strip("/").split("/") if p]
        if len(parts) != 3 or parts[0] != "api":
            return self.send_error(404)
        action, project = parts[1], parts[2]
        st = load(self.ws, project)
        body = self._body()
        if action == "note":
            nid = f"n{int(time.time() * 1000) % 10**9:09d}"
            st["notes"].append({"id": nid, "v": int(body["v"]), "t": round(float(body["t"]), 2),
                                "text": str(body["text"])[:2000], "tag": body.get("tag") or "note",
                                "status": "draft", "at": time.strftime("%Y-%m-%d %H:%M")})
        elif action == "delete":
            st["notes"] = [n for n in st["notes"] if not (n["id"] == body["id"] and n["status"] == "draft")]
        elif action == "submit":
            k = 0
            for n in st["notes"]:
                if n["status"] == "draft":
                    n["status"] = "submitted"
                    k += 1
            body["count"] = k
        elif action == "approve":
            st["approved"] = {"v": int(body["v"]), "platforms": body.get("platforms") or [],
                              "at": time.strftime("%Y-%m-%d %H:%M")}
        else:
            return self.send_error(404)
        save(self.ws, project, st)
        self._json(st)


def cmd_serve(a) -> None:
    ws = ws_root(a.workspace)
    Handler.ws = ws
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    url = f"http://localhost:{a.port}/"
    print(f"review player on {url}  (workspace {ws})", flush=True)
    if a.open:
        webbrowser.open(url)
    srv.serve_forever()


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("serve"); s.add_argument("--port", type=int, default=4747); s.add_argument("--open", action="store_true")
    s = sp.add_parser("add-version"); s.add_argument("project"); s.add_argument("video"); s.add_argument("--edl"); s.add_argument("--summary")
    s = sp.add_parser("pending"); s.add_argument("project")
    s = sp.add_parser("applied"); s.add_argument("project"); s.add_argument("ids", nargs="+"); s.add_argument("--version", type=int, required=True)
    s = sp.add_parser("status"); s.add_argument("project")
    sp.add_parser("list")
    a = ap.parse_args()
    {"serve": cmd_serve, "add-version": cmd_add_version, "pending": cmd_pending,
     "applied": cmd_applied, "status": cmd_status, "list": cmd_list}[a.cmd](a)


if __name__ == "__main__":
    main()
