#!/usr/bin/env python3
"""Отправляет в Telegram отчёт об изменениях (если есть что отправлять)."""
import hashlib, json, os, sys, urllib.request, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHANGES = os.path.join(ROOT, "scripts", "changes.json")
TOKEN = os.environ.get("TG_TOKEN", "").strip()
CHAT = os.environ.get("TG_CHAT", "").strip()

if not TOKEN or not CHAT:
    print("telegram: секреты не заданы — пропускаю")
    sys.exit(0)

try:
    ch = json.load(open(CHANGES, encoding="utf-8"))
except Exception:
    print("telegram: нет changes.json")
    sys.exit(0)

BASE = "https://jenyaveselov.github.io/geroev31/"
lines = []
for p in ch.get("prices", []):
    d = p["new"] - p["old"]
    sign = "−" if d < 0 else "+"
    lines.append(
        f'• <a href="{BASE}#{p["n"]}">№{p["n"]}</a> {p["addr"]}: '
        f'{p["old"]/1e6:.2f} → {p["new"]/1e6:.2f} млн ({sign}{abs(d)/1e3:.0f} тыс.)'
    )
for s in ch.get("sold", []):
    lines.append(f'• <a href="{BASE}#{s["n"]}">№{s["n"]}</a> {s["addr"]}: снято с продажи')
for n in ch.get("new", [])[:6]:
    lines.append(f"• новый лот {n['price']/1e6:.2f} млн — {n['addr']}")

if not lines:
    print("telegram: изменений нет — не шлю")
    sys.exit(0)

LAST = os.path.join(ROOT, "scripts", "tg_last.json")
digest = hashlib.sha1(("\n".join(lines)).encode("utf-8")).hexdigest()
try:
    prev = json.load(open(LAST, encoding="utf-8"))
except Exception:
    prev = {}
if prev.get("hash") == digest:
    print("telegram: такой дайджест уже отправляли — пропускаю")
    sys.exit(0)

text = "🏠 <b>Подборка у пр. Героев 31 обновилась</b>\n" + "\n".join(lines[:15])
text += f'\n<a href="{BASE}">Открыть страницу</a>'

data = urllib.parse.urlencode({
    "chat_id": CHAT,
    "text": text,
    "parse_mode": "HTML",
    "disable_web_page_preview": "true",
}).encode()

req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/sendMessage", data=data)
try:
    with urllib.request.urlopen(req, timeout=20) as r:
        print("telegram ok:", json.loads(r.read().decode()).get("ok"))
    json.dump({"hash": digest, "ts": ch.get("ts", "")}, open(LAST, "w", encoding="utf-8"))
except Exception as e:
    print("telegram error:", e, file=sys.stderr)
