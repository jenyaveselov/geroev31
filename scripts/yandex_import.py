#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Импорт карточек Яндекс Недвижимости из сохранённых страниц.

Яндекс отдаёт ботам капчу и не имеет публичного API, поэтому страницы сохраняет человек:
открыл карточку в браузере → Ctrl+S → «Веб-страница, полностью». Все сохранённые файлы
удобно складывать в одну папку.

Использование:
  python scripts/yandex_import.py --file "offer.html" --dry
  python scripts/yandex_import.py --dir "C:\\Users\\...\\Яндекс" --build
  python scripts/yandex_import.py --file offer.html --url "https://realty.yandex.ru/offer/..." --lat 59.85 --lon 30.14

Скрипт достаёт адрес, цену, площадь, комнаты, этаж, этажность, фото и координаты, затем добавляет
объявление через add_manual.py с --src yandex. Дубли по адресу/площади/этажу/цене пропускаются.
"""
import argparse
import json
import os
import re
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))


def read_html(path):
    with open(path, "rb") as f:
        raw = f.read()
    for enc in ("utf-8", "cp1251"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", "replace")


def jsonld_blocks(html):
    out = []
    for m in re.finditer(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            data = json.loads(m.group(1).strip())
        except Exception:
            continue
        for obj in (data if isinstance(data, list) else [data]):
            if isinstance(obj, dict):
                out.append(obj)
    return out


def walk(obj, keys):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in keys and v not in (None, "", [], {}):
                return v
        for v in obj.values():
            r = walk(v, keys)
            if r not in (None, "", [], {}):
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = walk(v, keys)
            if r not in (None, "", [], {}):
                return r
    return None


def num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace("\u00a0", " ").replace(" ", "").replace(",", ".")
    m = re.search(r"\d+(?:\.\d+)?", s)
    return float(m.group(0)) if m else None


def parse(html):
    data = {}
    blocks = jsonld_blocks(html)

    # --- адрес: сначала PostalAddress, потом og:title без «2-комнатная квартира, 54 м²,»
    def find_addr(obj):
        if isinstance(obj, dict):
            if obj.get("streetAddress") or obj.get("addressLocality"):
                parts = [str(v) for v in (obj.get("streetAddress"), obj.get("addressLocality")) if v]
                return ", ".join(parts)
            for v in obj.values():
                r = find_addr(v)
                if r:
                    return r
        elif isinstance(obj, list):
            for v in obj:
                r = find_addr(v)
                if r:
                    return r
        return None

    addr = None
    for b in blocks:
        found = find_addr(b)
        if found:
            addr = found.strip()
            break
    if not addr:
        m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.I)
        if m:
            t = m.group(1).strip()
            t = re.sub(r"^\s*\d+-?\s*комнат\w*\s*квартира\s*,?\s*", "", t, flags=re.I)
            t = re.sub(r"^\s*\d+(?:[.,]\d+)?\s*м²\s*,?\s*", "", t, flags=re.I)
            addr = t.strip() or None
    if addr:
        addr = re.sub(r",?\s*(Санкт-Петербург|СПб|Ленинград|Петербург)\s*$", "", addr.strip(), flags=re.I)
        addr = re.sub(r"\s{2,}", " ", addr).strip(" ,")

    # --- цена
    price = None
    for b in blocks:
        price = num(walk(b, {"price", "lowPrice"}))
        if price:
            break
    if not price:
        m = re.search(r"(\d[\d\s\u00a0]{5,})\s*(?:₽|руб)", html)
        price = num(m.group(1)) if m else None

    # --- площадь / комнаты / этаж / этажность
    area = None
    for b in blocks:
        area = num(walk(b, {"floorSize", "totalArea", "area"}))
        if area:
            break
    text = re.sub(r"<[^>]+>", " ", html).replace("&nbsp;", " ").replace("\u00a0", " ")
    if not area:
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*м²", text)
        area = num(m.group(1)) if m else None

    rooms = None
    m = re.search(r"(\d+)\s*-?\s*комнат", text, re.I)
    if m:
        rooms = int(m.group(1))

    floor = floors = None
    m = re.search(r"(\d+)\s*(?:из|/)\s*(\d+)\s*этаж", text, re.I)
    if m:
        floor, floors = int(m.group(1)), int(m.group(2))
    else:
        m = re.search(r"(\d+)\s*-?й?\s*этаж", text, re.I)
        if m:
            floor = int(m.group(1))
        m = re.search(r"(\d+)\s*этаж(?:ей|ный)", text, re.I)
        if m:
            floors = int(m.group(1))

    # --- фото
    photos = []
    for b in blocks:
        im = walk(b, {"image"})
        if im:
            photos = [im] if isinstance(im, str) else [x for x in im if isinstance(x, str)]
            if photos:
                break
    if not photos:
        photos = re.findall(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', html, re.I)[:5]

    # --- координаты
    lat = lon = None
    m = re.search(r'"lat(?:itude)?"\s*:\s*(5\d\.\d{3,})[^}]{0,80}?"lo(?:n|ngitude)"\s*:\s*(3\d\.\d{3,})', html)
    if m:
        lat, lon = float(m.group(1)), float(m.group(2))
    else:
        m = re.search(r'"coordinates"\s*:\s*\[\s*(3\d\.\d{3,})\s*,\s*(5\d\.\d{3,})', html)
        if m:
            lon, lat = float(m.group(1)), float(m.group(2))

    # --- ссылка
    url = None
    m = re.search(r'<link[^>]+rel="canonical"[^>]+href="([^"]+)"', html, re.I)
    if m:
        url = m.group(1)
    if not url:
        m = re.search(r'https://realty\.yandex\.ru/offer/[0-9a-f-]+/?', html)
        url = m.group(0) if m else None

    data.update({"addr": addr, "price": price, "area": area, "rooms": rooms,
                 "floor": floor, "floors": floors, "photos": photos[:12],
                 "lat": lat, "lon": lon, "url": url})
    return data


def add_item(d, a):
    cmd = [sys.executable, os.path.join(BASE, "add_manual.py"), "--src", "yandex",
           "--addr", str(d["addr"]), "--area", str(d["area"]), "--price", str(int(d["price"])),
           "--url", str(d["url"])]
    if d.get("rooms"):
        cmd += ["--rooms", str(d["rooms"])]
    if d.get("floor"):
        cmd += ["--floor", str(d["floor"])]
    if d.get("floors"):
        cmd += ["--floors", str(d["floors"])]
    if d.get("lat") is not None and d.get("lon") is not None:
        cmd += ["--lat", str(d["lat"]), "--lon", str(d["lon"])]
    if d.get("photos"):
        cmd += ["--photos", ",".join(d["photos"])]

    print("  добавляю…")
    r = subprocess.run(cmd, cwd=BASE, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    if "уже есть" in out:
        print("  уже есть в базе — пропущено")
        return 3
    shown = (r.stdout or "").strip()
    if shown:
        print("  " + shown.replace("\n", "\n  "))
    if r.returncode != 0:
        print("  ошибка:", (r.stderr or "").strip()[-300:])
    return r.returncode


def process_one(path, a):
    """0 — добавлено, 3 — дубль, иначе ошибка."""
    d = parse(read_html(path))
    d["url"] = a.url or d.get("url")
    d["lat"] = a.lat if a.lat is not None else d.get("lat")
    d["lon"] = a.lon if a.lon is not None else d.get("lon")
    if a.rooms is not None:
        d["rooms"] = a.rooms

    print("  распознано:")
    for k in ("addr", "price", "area", "rooms", "floor", "floors", "lat", "lon", "url"):
        print(f"    {k:7}: {d.get(k)}")
    print(f"    фото   : {len(d.get('photos') or [])}")

    missing = [k for k in ("addr", "price", "area") if not d.get(k)]
    if missing:
        print("  НЕ ХВАТАЕТ:", ", ".join(missing), "— файл пропущен")
        return 1
    if not d.get("url") or "yandex" not in (d.get("url") or ""):
        print('  нет ссылки на Яндекс — добавьте --url "https://realty.yandex.ru/offer/..."')
        return 1
    if a.dry:
        print("  (dry) ничего не записано")
        return 0
    return add_item(d, a)


def main():
    p = argparse.ArgumentParser(description="Импорт карточек Яндекс Недвижимости из сохранённых страниц")
    p.add_argument("--file", default=None, help="сохранённая страница (Ctrl+S)")
    p.add_argument("--dir", default=None, help="папка с сохранёнными страницами (*.html)")
    p.add_argument("--build", action="store_true", help="пересобрать страницу после импорта")
    p.add_argument("--url", default=None, help="ссылка на объявление, если не нашлась в файле")
    p.add_argument("--lat", type=float, default=None)
    p.add_argument("--lon", type=float, default=None)
    p.add_argument("--rooms", type=int, default=None)
    p.add_argument("--dry", action="store_true", help="только показать распознанное")
    a = p.parse_args()

    files = []
    if a.file:
        files.append(a.file)
    if a.dir:
        if not os.path.isdir(a.dir):
            print("нет такой папки:", a.dir)
            return 2
        for name in sorted(os.listdir(a.dir)):
            if name.lower().endswith((".html", ".htm")):
                files.append(os.path.join(a.dir, name))
    if not files:
        print("Укажите --file <страница.html> или --dir <папка с сохранёнными страницами>")
        return 2

    added = skipped = failed = 0
    for f in files:
        if len(files) > 1:
            print(f"\n--- {os.path.basename(f)}")
        try:
            rc = process_one(f, a)
        except Exception as e:
            print("  ошибка разбора:", type(e).__name__, str(e)[:120])
            rc = 1
        if rc == 0:
            added += 1
        elif rc == 3:
            skipped += 1
        else:
            failed += 1

    if len(files) > 1:
        print(f"\nитого: добавлено {added}, уже было {skipped}, не разобрано {failed}")

    if a.build and added and not a.dry:
        print("\nпересобираю страницу…")
        r = subprocess.run([sys.executable, os.path.join(BASE, "build.py"), "--fast"],
                           cwd=os.path.dirname(BASE), capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        print((r.stdout or "").strip()[-300:])

    if added:
        print("\nГотово. Осталось опубликовать scripts/avito_items.json (публикация — см. PROJECT.md).")
    return 0 if (added or skipped) else 1


if __name__ == "__main__":
    sys.exit(main())
