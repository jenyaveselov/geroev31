#!/usr/bin/env python3
"""Локальный сервер публикации настроек шапки.

Принимает POST /publish с JSON {cols, gap, order, height}, вносит значения
в repo/scripts/dbview.js, пересобирает страницу и публикует на GitHub.

Запуск:  python tools/publish_header.py
Страница дизайн-системы обращается к http://127.0.0.1:8765/publish
"""
import base64
import json
import os
import re
import subprocess
import sys
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.join(BASE, "repo")
DBVIEW = os.path.join(REPO, "scripts", "dbview.js")
INDEX = os.path.join(REPO, "index.html")
BUILD = os.path.join(REPO, "scripts", "build.py")
PORT = 8765

OWNER, NAME, BRANCH = "jenyaveselov", "geroev31", "main"


def token():
    p = os.path.join(os.environ.get("TEMP", "/tmp"), "ght.txt")
    try:
        return open(p, encoding="utf-8").read().strip()
    except Exception:
        return os.environ.get("GH_TOKEN", "").strip()


def gh_put(path, local, message):
    t = token()
    if not t:
        return "нет токена (%TEMP%\\ght.txt)"
    data = base64.b64encode(open(local, "rb").read()).decode()
    url = f"https://api.github.com/repos/{OWNER}/{NAME}/contents/{path}"
    hdr = {"Authorization": f"token {t}", "User-Agent": "publish-header", "Accept": "application/vnd.github+json"}
    sha = None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=30) as r:
            sha = json.loads(r.read().decode()).get("sha")
    except Exception:
        pass
    body = json.dumps({"message": message, "content": data, "branch": BRANCH, **({"sha": sha} if sha else {})}).encode()
    req = urllib.request.Request(url, data=body, headers={**hdr, "Content-Type": "application/json"}, method="PUT")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return "ok" if r.status in (200, 201) else f"HTTP {r.status}"
    except Exception as e:
        return f"ошибка: {e}"


def apply(cfg):
    src = open(DBVIEW, encoding="utf-8").read()
    cols = cfg.get("cols") or "48px 1fr 40px 70px 36px"
    gap = int(cfg.get("gap", 4))
    height = int(cfg.get("height", 42))
    order = cfg.get("order") or ["hmap", "filters", "area", "ppm", "walk"]
    order = [k for k in order if k in ("hmap", "filters", "area", "ppm", "walk")]

    src = re.sub(r"var HEADCOLS = '[^']*';", f"var HEADCOLS = '{cols}';", src, count=1)
    src = re.sub(r"var HEADGAP = \d+;", f"var HEADGAP = {gap};", src, count=1)
    src = re.sub(r"var HEADHEIGHT = \d+;", f"var HEADHEIGHT = {height};", src, count=1)
    offs = cfg.get("offsets") or {}
    if "var HEADOFFSETS" in src:
        src = re.sub(r"var HEADOFFSETS = \{[^\}]*\};",
                     "var HEADOFFSETS = " + json.dumps(offs) + ";", src, count=1)
    src = re.sub(r"var HEADORDER = \[[^\]]*\];",
                 "var HEADORDER = [" + ", ".join("'" + k + "'" for k in order) + "];", src, count=1)
    open(DBVIEW, "w", encoding="utf-8").write(src)

    r = subprocess.run([sys.executable, BUILD, "--fast"], capture_output=True, text=True, cwd=REPO)
    if r.returncode != 0:
        return "сборка упала: " + (r.stderr or "")[-300:]

    res = []
    res.append("dbview.js: " + gh_put("scripts/dbview.js", DBVIEW, "ui: шапка таблицы — раскладка из редактора"))
    if os.path.exists(INDEX):
        res.append("index.html: " + gh_put("index.html", INDEX, "site: обновление страницы"))
    return "; ".join(res)


def put_icon(cfg):
    name = (cfg.get("name") or "").strip()
    svg = cfg.get("svg") or ""
    if not name or "<svg" not in svg:
        return "нужно имя и SVG-содержимое"
    safe = re.sub(r"[^a-zA-Z0-9_.-]", "", name)
    if not safe:
        return "некорректное имя"
    path = os.path.join(REPO, "icons", safe + ".svg")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(svg)

    r = subprocess.run([sys.executable, BUILD, "--fast"], capture_output=True, text=True, cwd=REPO)
    if r.returncode != 0:
        return "сборка упала: " + (r.stderr or "")[-300:]

    res = [f"icons/{safe}.svg: " + gh_put(f"icons/{safe}.svg", path, f"icons: новая иконка {safe}")]
    if os.path.exists(INDEX):
        res.append("index.html: " + gh_put("index.html", INDEX, f"site: иконка {safe}"))
    dp = os.path.join(REPO, "design.html")
    if os.path.exists(dp):
        res.append("design.html: " + gh_put("design.html", dp, "site: обновление иконок"))
    return "; ".join(res)


class H(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps({"ok": True, "service": "publish-header"}).encode())

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            cfg = json.loads(self.rfile.read(n) or b"{}")
            if self.path.rstrip("/").endswith("/icon"):
                msg = put_icon(cfg)
            else:
                msg = apply(cfg)
            out = {"ok": True, "result": msg}
        except Exception as e:
            out = {"ok": False, "error": str(e)}
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(out, ensure_ascii=False).encode())

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print(f"Сервер публикации: http://127.0.0.1:{PORT}/publish")
    print("Оставь это окно открытым. Ctrl+C — остановить.")
    HTTPServer(("127.0.0.1", PORT), H).serve_forever()
