"""Local live server for the room picker (python -m kwin v2serve).

Lets the page run v2recover -> v2sync for a room the user just opened in
KakaoTalk, then shows its messages without a reload.

Safety: binds 127.0.0.1 only; every request needs the per-run secret token
(query ?t= for the page, X-Kakao-Token header for the API); Host must be the
loopback address and a present Origin must be this server; no CORS headers.
"""
from __future__ import annotations

import hmac
import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional

from . import viewer, winrooms

LOG_KEEP = 40
MAX_ROOMS = 100
EXPORT_FORMATS = ("json", "csv", "txt")
EXPORT_MAX_BYTES = 512 * 1024 * 1024
STEP_TIMEOUT = 600
HEX_KEY = re.compile(r"[0-9a-fA-F]{32,}")
STEPS = (("v2recover", "열쇠 찾는 중"), ("v2sync", "복호화하고 정리하는 중"))


class RecoverJob:
    """One recover+sync run at a time; the page polls its state."""

    def __init__(self, project_root: str, out_root: str, out_dir: str) -> None:
        self.project_root = project_root
        self.out_root = out_root
        self.out_dir = out_dir
        self.lock = threading.Lock()
        self.state: Dict[str, Any] = {"status": "idle"}

    def snapshot(self) -> Dict[str, Any]:
        with self.lock:
            snap = dict(self.state)
        if snap.get("startedAt"):
            snap["elapsed"] = int(time.time() - snap["startedAt"])
        return snap

    def start(self, chat_ids: List[str]) -> bool:
        with self.lock:
            if self.state.get("status") == "running":
                return False
            self.state = {"status": "running", "chatIds": chat_ids, "stage": STEPS[0][1],
                          "log": [], "startedAt": time.time()}
        threading.Thread(target=self._run, args=(chat_ids,), daemon=True).start()
        return True

    def _set(self, **kw: Any) -> None:
        with self.lock:
            self.state.update(kw)

    def _log(self, line: str) -> None:
        line = HEX_KEY.sub("[hidden]", line.rstrip())
        if not line:
            return
        with self.lock:
            self.state["log"] = (self.state.get("log", []) + [line])[-LOG_KEEP:]

    def _step(self, command: str) -> int:
        env = dict(os.environ, KAKAO_WIN_OUT=self.out_root, PYTHONIOENCODING="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "kwin", command], cwd=self.project_root, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            encoding="utf-8", errors="replace",
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            self._log(line)
        try:
            return proc.wait(timeout=STEP_TIMEOUT)
        except subprocess.TimeoutExpired:
            proc.kill()
            return -1

    def _run(self, chat_ids: List[str]) -> None:
        # One v2recover pass scans the whole KakaoTalk process, so every room
        # whose window is open is collected together in this single run.
        before = viewer.recovered_counts(self.out_dir)
        for command, label in STEPS:
            self._set(stage=label)
            code = self._step(command)
            if code != 0:
                self._set(status="failed", stage=label,
                          error=f"python -m kwin {command} 이(가) 실패했습니다 (종료 코드 {code}).")
                return
        counts = viewer.recovered_counts(self.out_dir)
        results = {cid: {"before": before.get(cid, 0), "after": counts.get(cid, 0),
                         "got": counts.get(cid, 0) > 0} for cid in chat_ids}
        self._set(status="done", stage="끝", results=results, counts=counts)


def _make_handler(token: str, port: int, job: RecoverJob, out_dir: str) -> type:
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    allowed_origins = {f"http://{h}" for h in allowed_hosts}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:  # keep tokens out of logs
            return

        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code: int, obj: Any) -> None:
            self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"),
                       "application/json; charset=utf-8")

        def _trusted(self, given: Optional[str]) -> bool:
            if self.headers.get("Host") not in allowed_hosts:
                return False
            origin = self.headers.get("Origin")
            if origin is not None and origin not in allowed_origins:
                return False
            return bool(given) and hmac.compare_digest(given, token)

        def do_GET(self) -> None:  # noqa: N802
            url = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(url.query)
            if url.path == "/":
                if not self._trusted((qs.get("t") or [None])[0]):
                    return self._send(403, "주소의 비밀값이 맞지 않습니다. v2serve가 출력한 주소로 여세요.".encode(), "text/plain; charset=utf-8")
                html = viewer.render_html(viewer.build_payload(out_dir), {"token": token})
                return self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")
            if not self._trusted(self.headers.get("X-Kakao-Token")):
                return self._json(403, {"error": "forbidden"})
            if url.path == "/api/job":
                return self._json(200, job.snapshot())
            if url.path == "/api/windows":
                ids = [c for c in (qs.get("chatIds") or [""])[0].split(",") if c.isdigit()][:MAX_ROOMS]
                titles = winrooms.open_room_titles()
                names = viewer.room_titles(out_dir, ids)
                is_open = {c: titles is not None and winrooms.is_room_open(names.get(c, ""), titles)
                           for c in ids}
                return self._json(200, {"available": titles is not None, "titles": titles or [],
                                        "open": is_open})
            if url.path == "/api/room":
                chat_id = (qs.get("chatId") or [""])[0]
                if not chat_id.isdigit():
                    return self._json(400, {"error": "chatId must be digits"})
                return self._json(200, viewer.room_payload(out_dir, chat_id))
            return self._json(404, {"error": "not found"})

        def _export(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > EXPORT_MAX_BYTES:
                return self._json(413, {"error": "export too large or empty"})
            try:
                body = json.loads(self.rfile.read(length))
            except (ValueError, json.JSONDecodeError):
                return self._json(400, {"error": "bad json"})
            fmt = body.get("format")
            content = body.get("content")
            if fmt not in EXPORT_FORMATS or not isinstance(content, str):
                return self._json(400, {"error": "format must be json, csv or txt"})
            folder = os.path.join(out_dir, "exports")
            os.makedirs(folder, exist_ok=True)
            name = time.strftime("kakao-export-%Y%m%d-%H%M%S.") + fmt
            target = os.path.join(folder, name)
            with open(target, "w", encoding="utf-8", newline="") as f:
                f.write(content)
            return self._json(200, {"path": target})

        def do_POST(self) -> None:  # noqa: N802
            if not self._trusted(self.headers.get("X-Kakao-Token")):
                return self._json(403, {"error": "forbidden"})
            path = urllib.parse.urlparse(self.path).path
            if path == "/api/export":
                return self._export()
            if path != "/api/recover":
                return self._json(404, {"error": "not found"})
            try:
                length = min(int(self.headers.get("Content-Length") or 0), 4096)
                body = json.loads(self.rfile.read(length) or b"{}")
            except (ValueError, json.JSONDecodeError):
                return self._json(400, {"error": "bad json"})
            rooms = body.get("rooms")
            if not isinstance(rooms, list):
                rooms = [{"chatId": body.get("chatId"), "force": body.get("force")}]
            rooms = [r for r in rooms if isinstance(r, dict)][:MAX_ROOMS]
            if not rooms or not all(str(r.get("chatId", "")).isdigit() for r in rooms):
                return self._json(400, {"error": "chatId must be digits"})
            titles = winrooms.open_room_titles()
            names = viewer.room_titles(out_dir, [str(r["chatId"]) for r in rooms])
            ready = [str(r["chatId"]) for r in rooms
                     if r.get("force") or titles is None
                     or winrooms.is_room_open(names.get(str(r["chatId"]), ""), titles)]
            if not ready:
                return self._json(412, {"error": "room_not_open", "openTitles": titles or []})
            if not job.start(ready):
                return self._json(409, {"error": "already running", "job": job.snapshot()})
            return self._json(202, job.snapshot())

    return Handler


def serve(project_root: str, out_root: str, out_dir: str, port: int, open_browser: bool) -> None:
    token = secrets.token_urlsafe(24)
    server = ThreadingHTTPServer(("127.0.0.1", port), BaseHTTPRequestHandler)
    real_port = server.server_address[1]
    job = RecoverJob(project_root, out_root, out_dir)
    server.RequestHandlerClass = _make_handler(token, real_port, job, out_dir)
    url = f"http://127.0.0.1:{real_port}/?t={token}"
    print("Room picker (live) running. Ctrl+C to stop.")
    print("  open:", url)
    print("  The address contains a one-time secret. Do not share it.")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
