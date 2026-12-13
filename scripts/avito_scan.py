#!/usr/bin/env python3
"""Полуавтоматический поиск объявлений на Авито по нашим адресам.

Запускать на своём компьютере, когда Edge закрыт. Скрипт использует твой профиль
Edge (там живые куки Авито), открывает поиск по адресам из базы, вытаскивает
карточки и предлагает добавить новые.

Пример:
  python scripts/avito_scan.py --limit 8
  python scripts/avito_scan.py --addr "Захарова 12" --addr "Героев, 26"
"""
import argparse, json, os, re, subprocess, sys, tempfile

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
from datetime import date

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(BASE, "scripts", "db.json")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PROFILE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Edge", "User Data")
SEARCH = "https://www.avito.ru/sankt-peterburg/kvartiry/prodam?q={q}"

ITEM_RE = re.compile(r'data-marker="item"(.*?)</div>\s*</div>\s*</div>', re.S)
TITLE_RE = re.compile(r'data-marker="item-title"[^>]*>([^<]+)<')
PRICE_RE = re.compile(r'data-marker="item-price"[^>]*>\s*([^<]+)<')
LINK_RE = re.compile(r'href="(/sankt-peterburg/[^"]+_\d+)"')


def edge_running():
    for name in ("lockfile", "SingletonLock"):
        if os.path.exists(os.path.join(PROFILE, name)):
            return True
    tmp = os.path.join(tempfile.gettempdir(), "avito_tl.txt")
    try:
        with open(tmp, "w", encoding="utf-8", errors="ignore") as f:
            subprocess.run(["tasklist"], stdout=f, timeout=15)
        with open(tmp, encoding="utf-8", errors="ignore") as f:
            return "msedge.exe" in f.read().lower()
    except Exception:
        return False


def fetch(query, wait_ms=9000):
    url = SEARCH.format(q=query.replace(" ", "+"))
    if edge_running():
        return ""
    cmd = [EDGE, "--headless=new", "--disable-gpu", "--user-data-dir=" + PROFILE,
           "--no-first-run", "--virtual-time-budget=%d" % wait_ms, "--dump-dom", url]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        return out.stdout or ""
    except Exception as e:
        return ""


def parse(html):
    found = []
    for m in LINK_RE.finditer(html):
        href = m.group(1)
        start = max(0, m.start() - 1200)
        chunk = html[start:m.end() + 800]
        t = TITLE_RE.search(chunk)
        p = PRICE_RE.search(chunk)
        if not t or not p:
            continue
        price = re.sub(r"[^\d]", "", p.group(1))
        if not price:
            continue
        found.append({"title": t.group(1).strip(), "price": int(price),
                      "url": "https://www.avito.ru" + href})
    seen, uniq = set(), []
    for f in found:
        if f["url"] in seen:
            continue
        seen.add(f["url"])
        uniq.append(f)
    return uniq



def guess_fields(title):
    area = None
    floor = None
    total = None
    m = re.search(r"([0-9]+[.,][0-9]+)\s*\u043c", title)
    if m:
        area = float(m.group(1).replace(",", "."))
    f = re.search(r"([0-9]+)\s*/\s*([0-9]+)\s*\u044d\u0442", title)
    if f:
        floor = int(f.group(1))
        total = int(f.group(2))
    else:
        f2 = re.search(r"([0-9]+)\s*\u044d\u0442", title)
        if f2:
            floor = int(f2.group(1))
    return area, floor, total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--addr", action="append", default=[])
    ap.add_argument("--limit", type=int, default=8)
    a = ap.parse_args()

    if edge_running():
        print("Edge запущен. Закрой браузер полностью и запусти скрипт снова —")
        print("иначе он не сможет использовать твой профиль с куками Авито.")
        return 1

    db = json.load(open(DB, encoding="utf-8"))
    items = db.get("items", [])
    addrs = a.addr or []
    if not addrs:
        counts = {}
        for it in items:
            if it.get("status") == "gone":
                continue
            key = (it.get("addr") or "").split(",")[0].strip()
            if key:
                counts[key] = counts.get(key, 0) + 1
        addrs = [k for k, _ in sorted(counts.items(), key=lambda kv: -kv[1])[:a.limit]]

    print("Ищу по адресам:", ", ".join(addrs))
    candidates = []
    for adr in addrs:
        html = fetch(adr)
        if "captcha" in html.lower() or "Подтвердите" in html:
            print("  %-28s капча Авито — открой вручную, скрипт не пройдёт" % adr)
            continue
        found = parse(html)
        print("  %-28s найдено: %d" % (adr, len(found)))
        for f in found:
            candidates.append(f)

    if not candidates:
        print("Ничего не найдено (либо капча, либо объявлений нет).")
        return 0

    known = []
    for it in items:
        known.append((it.get("addr") or "", int(it.get("price") or 0)))
    fresh = []
    for c in candidates:
        price = c["price"]
        dup = any(abs(price - kp) <= max(50000, price * 0.02) for _, kp in known if kp)
        if dup:
            continue
        fresh.append(c)

    if not fresh:
        print("Все найденные объявления уже есть в базе (совпали по цене).")
        return 0

    print("\nНовые кандидаты:")
    for i, c in enumerate(fresh, 1):
        print("  %2d) %-58s %s млн  %s" % (i, c["title"][:58], round(c["price"] / 1e6, 2), c["url"]))

    try:
        ans = input("\nДобавить номера через пробел (Enter — ничего): ").strip()
    except EOFError:
        return 0
    if not ans:
        return 0

    for part in ans.split():
        try:
            idx = int(part)
        except ValueError:
            continue
        if idx < 1 or idx > len(fresh):
            continue
        c = fresh[idx - 1]
        area, floor, total = guess_fields(c["title"])
        if not area:
            print("  пропускаю: не смог определить площадь —", c["title"][:60])
            continue
        cmd = [sys.executable, os.path.join(BASE, "scripts", "add_manual.py"),
               "--addr", c["title"].split(",")[0][:80],
               "--area", str(area), "--price", str(c["price"]), "--url", c["url"],
               "--note", "Авито: " + c["title"]]
        if floor:
            cmd += ["--floor", str(floor)]
        if total:
            cmd += ["--floors", str(total)]
        subprocess.run(cmd)
    print("Готово. Проверь вывод add_manual.py: при необходимости уточни этаж и этажность.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
