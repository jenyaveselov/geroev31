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
    s = str(v).replace("\u00a0", " ").replace(" ", "").replace(",", ".")
    m = re.search(r"\d+(?:\.\d+)?", s)
    return float(m.group(0)) if m else None


STREET = re.compile(
    r"(улица|ул\.|проспект|пр-т|пр\.|шоссе|переулок|пер\.|бульвар|б-р|набережная|наб\.|"
    r"площадь|пл\.|аллея|проезд|линия|квартал)\b[^\n]{2,80}",
    re.I,
)


def parse_text(text):
    t = text.replace("\u00a0", " ")
    lines = [l.strip() for l in t.split("\n") if l.strip()]
    d = {}

    # цена: «8 950 000 ₽», «8 950 000 руб.», «8,95 млн ₽»
    price = None
    m = re.search(r"(\d[\d\s]{4,})\s*(?:₽|руб)", t)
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
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*м²", t)
    d["area"] = num(m.group(1)) if m else None

    # комнаты
    m = re.search(r"(\d+)\s*-?\s*комнат", t, re.I)
    d["rooms"] = int(m.group(1)) if m else None
    if d["rooms"] is None and re.search(r"студи", t, re.I):
        d["rooms"] = 0

    # этаж
    m = re.search(r"(\d+)\s*из\s*(\d+)\s*этаж", t, re.I)
    if not m:
        m = re.search(r"(\d+)\s*этаж\s*из\s*(\d+)", t, re.I)
    if m:
        d["floor"], d["floors"] = int(m.group(1)), int(m.group(2))
    else:
        m = re.search(r"(\d+)\s*-?\s*й?\s*этаж", t, re.I)
        d["floor"] = int(m.group(1)) if m else None
        m = re.search(r"(\d+)\s*этаж(?:ей|ный|ного)", t, re.I)
        d["floors"] = int(m.group(1)) if m else None

    # адрес: строка с улицей и номером дома
    addr = None
    for line in lines:
        m = STREET.search(line)
        if not m:
            continue
        cand = m.group(0)
        if not re.search(r"\d", cand):
            continue
        # отрезаем «хвосты» от навигации и метро
        cand = re.split(r"\s+(?:м\.|метро|мин\.|пешком|рядом|до метро)", cand, flags=re.I)[0]
        cand = cand.strip(" .,·|")
        addr = cand
        break
    if not addr:
        # фолбэк: первая строка, похожая на адрес
        for line in lines[:12]:
            if re.search(r"\d", line) and len(line) < 90 and not re.search(r"₽|м²|этаж", line):
                addr = line.strip(" .,·|")
                break
    if addr:
        addr = re.sub(r",?\s*(Санкт-Петербург|СПб|Ленинград)\s*$", "", addr, flags=re.I)
        addr = re.sub(r"\s{2,}", " ", addr).strip(" ,")
    d["addr"] = addr

    return d




def geocode(addr):
    """Координаты дома по адресу через OpenStreetMap (Nominatim)."""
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
