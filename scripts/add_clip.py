#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Добавить карточку объявления в категорию «Моё» из текста, скопированного из браузера.

Как пользоваться:
  1. Открыть страницу карточки в браузере (Яндекс Недвижимость, ЦИАН, Авито — любой сайт).
  2. Ctrl+A, Ctrl+C.
  3. Запустить:  python scripts/add_clip.py
     Можно добавить ссылку на источник:  python scripts/add_clip.py --url "https://..."

Скрипт разбирает скопированный текст (адрес, цена, площадь, комнаты, этаж), спрашивает
подтверждение и добавляет объявление с источником `my` — на карте оно синее, в настройках
есть отдельный переключатель «Моё».

Дополнительно:
  --file путь.txt   взять текст из файла вместо буфера
  --dry             только показать, что распознано
  --yes             без вопроса о подтверждении
  --lat/--lon       координаты вручную, если их нет в тексте
"""
import argparse
import json
import io
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
ADD = os.path.join(BASE, "add_manual.py")


def read_clipboard():
    """Читает текст из буфера обмена через PowerShell (Windows)."""
    ps = ("Add-Type -AssemblyName System.Windows.Forms; "
          "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; "
          "[System.Windows.Forms.Clipboard]::GetText()")
    r = subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", ps],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (r.stdout or "")


def num(v):
    if v is None:
        return None
    s = re.sub(r"\s+", "", str(v)).replace(",", ".")
    m = re.search(r"\d+(?:\.\d+)?", s)
    return float(m.group(0)) if m else None


STREET = re.compile(
    r"(?:(?:улица|ул\.?|проспект|пр-т|пр\.?|шоссе|переулок|пер\.?|бульвар|б-р|набережная|наб\.?|"
    r"площадь|пл\.?|аллея|проезд|линия|квартал)\s+)[^\n]{2,80}",
    re.I,
)


def parse_text(text):
    t = text.replace("\u00a0", " ").replace("\r\n", "\n").replace("\r", "\n")
    lines = [l.strip() for l in t.split("\n") if l.strip()]
    d = {}

    # цена: «8 950 000 ₽», «8 950 000 руб.», «8,95 млн ₽»
    price = None
    m = re.search(r"(?<![\w])(\d{1,3}(?:[ \t]\d{3})+|\d{4,})(?:[.,]\d+)?[ \t]*(?:₽|руб\.?|RUB)", t, re.I)
    if m:
        price = num(m.group(1))
    if not price:
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*млн", t, re.I)
        if m:
            price = num(m.group(1))
            if price:
                price = price * 1_000_000
    d["price"] = int(price) if price else None

    # площадь
    m = re.search(r"(\d+(?:[.,]\d+)?)[ \t]*(?:м²|м2|кв\.?[ \t]*м\.?)", t, re.I)
    if not m:
        m = re.search(r"(?:общая[ \t]+)?площад[ьи][ \t]*[:\-]?[ \t]*(\d+(?:[.,]\d+)?)", t, re.I)
    d["area"] = num(m.group(1)) if m else None

    # комнаты
    rooms = None
    m = re.search(r"(\d+)[ \t]*-?[ \t]*комнат", t, re.I)
    if m:
        rooms = int(m.group(1))
    if rooms is None:
        m = re.search(r"(\d+)[ \t]*-[ \t]*к\.?[ \t]*квартир", t, re.I)
        if m:
            rooms = int(m.group(1))
    if rooms is None:
        m = re.search(r"(?:количество[ \t]+комнат|комнат[аы]?)[ \t]*[:\-]?[ \t]*(\d+)", t, re.I)
        if m:
            rooms = int(m.group(1))
    if rooms is None:
        m = re.search(r"(\d+)[ \t]*-?[ \t]*комн\.?", t, re.I)
        if m:
            rooms = int(m.group(1))
    if rooms is None:
        low = t.lower()
        for word, val in (("однокомнат", 1), ("двухкомнат", 2), ("двукомнат", 2),
                          ("трёхкомнат", 3), ("трехкомнат", 3),
                          ("четырёхкомнат", 4), ("четырехкомнат", 4), ("пятикомнат", 5)):
            if word in low:
                rooms = val
                break
    if rooms is None and re.search(r"студи", t, re.I):
        rooms = 0
    d["rooms"] = rooms

    # этаж
    floor = floors = None
    # «Этаж 4 из 18», «4 из 18 этаж», «4 этаж из 18», «4/18 этаж», «этаж 4/18»
    m = re.search(r"этаж[ \t]*[:\-]?[ \t]*(\d+)[ \t]*(?:из|/)[ \t]*(\d+)", t, re.I)
    if not m:
        m = re.search(r"(\d+)[ \t]*(?:из|/)[ \t]*(\d+)[ \t]*-?[ \t]*й?[ \t]*этаж", t, re.I)
    if not m:
        m = re.search(r"(\d+)[ \t]*-?[ \t]*й?[ \t]*этаж[ \t]*из[ \t]*(\d+)", t, re.I)
    if not m:
        m = re.search(r"(\d+)[ \t]*/[ \t]*(\d+)[ \t]*(?:этаж|эт\.?)", t, re.I)
    if m:
        floor, floors = int(m.group(1)), int(m.group(2))
    else:
        m = re.search(r"этаж[ \t]*[:\-]?[ \t]*(\d+)(?![ \t]*(?:из|/))", t, re.I)
        if m:
            floor = int(m.group(1))
        else:
            m = re.search(r"(\d+)[ \t]*-?[ \t]*й?[ \t]*этаж(?![ \t]*из\b|[а-яё])", t, re.I)
            if m:
                floor = int(m.group(1))
        m = re.search(r"(\d+)[ \t]*-?[ \t]*(?:й[ \t]*)?этаж(?:ей|а|ов|ный|ного|ном)", t, re.I)
        if m:
            floors = int(m.group(1))
        if floors is None:
            m = re.search(r"этажность[ \t]*[:\-]?[ \t]*(\d+)", t, re.I)
            if m:
                floors = int(m.group(1))
    d["floor"] = floor
    d["floors"] = floors

    # адрес: строка с улицей и номером дома
    addr = None
    for line in lines:
        m = STREET.search(line)
        if not m:
            continue
        cand = m.group(0)
        if not re.search(r"\d", cand):
            continue
        # отрезаем цену/площадь, если они попали в ту же строку
        cand = re.split(
            r"\s+(?=\d[\d \t]*\s*(?:₽|руб\.?|RUB))"
            r"|\s+(?=\d+(?:[.,]\d+)?\s*(?:м²|м2|кв\.?\s*м\.?))",
            cand, flags=re.I)[0]
        # отрезаем «хвосты» от навигации и метро
        cand = re.split(r"\s+(?:м\.|метро|мин\.|пешком|рядом|до метро)", cand, flags=re.I)[0]
        cand = cand.strip(" .,·|")
        addr = cand
        break
    if not addr:
        # фолбэк: первая строка, похожая на адрес
        for line in lines[:15]:
            if (re.search(r"\d", line) and len(line) < 90
                    and not re.search(r"₽|м²|м2|этаж|комнат|квартир|руб|млн|кв\.?\s*м", line, re.I)):
                addr = line.strip(" .,·|")
                break
    if addr:
        addr = re.sub(r"^\s*(?:г\.?\s*)?(?:Санкт-Петербург|СПб|Ленинград)\s*[, ]\s*", "", addr, flags=re.I)
        addr = re.sub(r",?\s*(?:Санкт-Петербург|СПб|Ленинград)\s*$", "", addr, flags=re.I)
        addr = re.sub(r"\s{2,}", " ", addr).strip(" ,")
    d["addr"] = addr

    return d




def geocode(addr):
    """Координаты дома по адресу: OpenStreetMap (Nominatim), затем уже известные дома из db.json."""
    q = addr + ", Санкт-Петербург"
    url = "https://nominatim.openstreetmap.org/search?format=json&limit=1&q=" + urllib.parse.quote(q)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "geroev31-my-cards/1.0 (personal project)"})
        with urllib.request.urlopen(req, timeout=25) as r:
            d = json.loads(r.read().decode("utf-8"))
        if d:
            return float(d[0]["lat"]), float(d[0]["lon"])
    except Exception:
        pass
    try:
        dbp = os.path.join(BASE, "db.json")
        if os.path.exists(dbp):
            db = json.load(open(dbp, encoding="utf-8"))
            key = re.sub(r"\s+", " ", addr).strip().lower()
            for it in db.get("items", []):
                a = re.sub(r"\s+", " ", str(it.get("addr") or "")).strip().lower()
                if a == key and it.get("lat") is not None and it.get("lon") is not None:
                    return float(it["lat"]), float(it["lon"])
    except Exception:
        pass
    return None, None


def main():
    p = argparse.ArgumentParser(description="Добавить карточку в категорию «Моё» из буфера обмена")
    p.add_argument("--file", default=None, help="файл с текстом вместо буфера")
    p.add_argument("--url", default=None, help="ссылка на объявление")
    p.add_argument("--lat", type=float, default=None)
    p.add_argument("--lon", type=float, default=None)
    p.add_argument("--dry", action="store_true")
    p.add_argument("--yes", action="store_true")
    a = p.parse_args()

    if a.file:
        text = io.open(a.file, encoding="utf-8", errors="replace").read()
    else:
        text = read_clipboard()
    text = (text or "").strip()
    if not text:
        print("Буфер пуст. Скопируйте страницу карточки (Ctrl+A, Ctrl+C) и повторите.")
        return 2

    d = parse_text(text)
    d["lat"], d["lon"], d["url"] = a.lat, a.lon, a.url
    if d.get("lat") is None and d.get("addr"):
        d["lat"], d["lon"] = geocode(d["addr"])
        if d.get("lat") is not None:
            print("координаты найдены по адресу:", d["lat"], d["lon"])

    print("распознано из скопированного текста:")
    for k in ("addr", "price", "area", "rooms", "floor", "floors", "lat", "lon", "url"):
        print(f"  {k:7}: {d.get(k)}")

    missing = [k for k in ("addr", "price", "area") if not d.get(k)]
    if missing:
        print("\nне хватает:", ", ".join(missing))
        print("Скопируйте страницу целиком (Ctrl+A, Ctrl+C). Если адрес нестандартный —")
        print("укажите его вручную: --url/--lat/--lon, либо добавьте через add_manual.py.")
        return 1
    if d.get("lat") is None or d.get("lon") is None:
        print("\nне хватает: координаты (не удалось определить по адресу; укажите --lat/--lon)")
        return 1

    if not a.yes and not a.dry:
        ans = input("\nДобавить в категорию «Моё»? [Enter — да, n — нет]: ").strip().lower()
        if ans in ("n", "no", "н", "нет"):
            print("отменено")
            return 0

    cmd = [sys.executable, ADD, "--src", "my",
           "--addr", str(d["addr"]), "--area", str(d["area"]), "--price", str(int(d["price"]))]
    if d.get("rooms") is not None:
        cmd += ["--rooms", str(d["rooms"])]
    if d.get("floor"):
        cmd += ["--floor", str(d["floor"])]
    if d.get("floors"):
        cmd += ["--floors", str(d["floors"])]
    if d.get("lat") is not None and d.get("lon") is not None:
        cmd += ["--lat", str(d["lat"]), "--lon", str(d["lon"])]
    if d.get("url"):
        cmd += ["--url", str(d["url"])]

    if a.dry:
        print("\n(dry) команда:", " ".join(cmd[1:]))
        return 0

    r = subprocess.run(cmd, cwd=BASE, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    print(out.strip())
    if "уже есть" in out:
        print("такое объявление уже есть в базе")
        return 0
    if r.returncode == 0:
        print("\nГотово. Дальше: python scripts/build.py --fast, затем публикация.")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
