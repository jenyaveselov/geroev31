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
import time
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


STREET_TYPE = (r"(?:улица|ул\.?|проспект|просп\.?|пр-т|пр\.?|шоссе|переулок|пер\.?|бульвар|бульв\.?|б-р|"
               r"набережная|наб\.?|площадь|пл\.?|аллея|проезд|линия|квартал)")
NAME_TOKEN = r"[A-Za-zА-Яа-яЁё0-9][A-Za-zА-Яа-яЁё0-9.\-]*"
HOUSE_PART = (r"(?:д\.?[ \t]*)?(?:\d+[А-Яа-яA-Za-z](?![А-Яа-яA-Za-z])\d*|\d+)"
              r"(?:[ \t]*(?:корп\.?|корпус|к|стр\.?|строение|ст\.?|лит\.?|литера)[ \t]*\d*[А-Яа-яA-Za-z]?)?")
HOUSE_TAIL = r"(?:[ \t]*,[ \t]*|[ \t]+)" + HOUSE_PART
# «улица Маршала Захарова, 12 к2», «ул. Стойкости, 14», «пр-т Ветеранов, 169к6»
ADDR_TYPE_FIRST = re.compile(
    STREET_TYPE + r"[ \t]+" + NAME_TOKEN + r"(?:[ \t]+" + NAME_TOKEN + r"){0,6}?" + HOUSE_TAIL, re.I)
# «Ленинский проспект, 51», «2-я Комсомольская улица, 8», «Петергофское шоссе, 19»
ADDR_NAME_FIRST = re.compile(
    NAME_TOKEN + r"(?:[ \t]+" + NAME_TOKEN + r"){0,6}[ \t]+" + STREET_TYPE + HOUSE_TAIL, re.I)

PRICE_RUB_RE = re.compile(
    r"(?<![\w])(\d{1,3}(?:[ \t]\d{3})+|\d{4,})(?:[.,]\d+)?[ \t]*(?:₽|руб\.?|RUB)", re.I)
PRICE_MLN_RE = re.compile(r"(?<![\w])(\d+(?:[.,]\d+)?)[ \t]*млн(?:[ \t]*₽)?", re.I)
PER_M2_RE = re.compile(
    r"(?<![\w])(\d{1,3}(?:[ \t]\d{3})+|\d{4,})(?:[.,]\d+)?[ \t]*(?:₽|руб\.?)[ \t]*/[ \t]*(?:м²|м2|кв\.?[ \t]*м\.?)",
    re.I)


def _price_context_excluded(before):
    return bool(re.search(r"(?:^|[^\w])(?:от|до|например)[ \t,.:-]*$", before, re.I))


def _extract_price(text, area=None):
    """Основная цена объявления, а не платёж по ипотеке, цена за метр или цена похожего лота."""
    per_m2 = [num(m.group(1)) for m in PER_M2_RE.finditer(text)]
    per_m2 = [v for v in per_m2 if v]
    cands = []
    for m in PRICE_RUB_RE.finditer(text):
        before = text[max(0, m.start() - 30):m.start()].lower()
        after = text[m.end():m.end() + 30].lower()
        if _price_context_excluded(before) or re.match(r"[ \t]*/[ \t]*м", after):
            continue
        v = num(m.group(1))
        if v:
            cands.append((v, after))
    if not cands:
        for m in PRICE_MLN_RE.finditer(text):
            before = text[max(0, m.start() - 30):m.start()].lower()
            after = text[m.end():m.end() + 45].lower()
            if _price_context_excluded(before) or re.match(r"[ \t]*/[ \t]*м", after):
                continue
            v = num(m.group(1))
            if v:
                cands.append((v * 1_000_000, after))
    # если известна площадь и цена за метр — сверяем: это самый надёжный признак основной цены
    if area and per_m2:
        for v, _after in cands:
            for pm in per_m2:
                if abs(pm * area - v) <= v * 0.015:
                    return int(round(v))
    # иначе пропускаем лоты, у которых сразу за ценой стоит цена за метр (блок похожих объявлений)
    for v, after in cands:
        if not re.search(r"₽[ \t]*/[ \t]*м|руб\.?[ \t]*/[ \t]*м", after):
            return int(round(v))
    return int(round(cands[0][0])) if cands else None


def parse_text(text):
    t = text.replace("\u00a0", " ").replace("\r\n", "\n").replace("\r", "\n")
    lines = [l.strip() for l in t.split("\n") if l.strip()]
    d = {}

    # площадь
    m = re.search(r"(\d+(?:[.,]\d+)?)[ \t]*(?:м²|м2|кв\.?[ \t]*м\.?)", t, re.I)
    if not m:
        m = re.search(r"(?:общая[ \t]+)?площад[ьи][ \t]*[:\-]?[ \t]*(\d+(?:[.,]\d+)?)", t, re.I)
    d["area"] = num(m.group(1)) if m else None

    # цена: «8 950 000 ₽», «8 950 000 руб.», «8,95 млн ₽»
    d["price"] = _extract_price(t, d["area"])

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
    m = re.search(r"этаж[ \t]*(?:[:\-][ \t]*)?(?:\r?\n[ \t]*)?(\d+)[ \t]*(?:из|/)[ \t]*(\d+)", t, re.I)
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

    # адрес: «улица ...», «Ленинский проспект, 51» и т.п. (тип улицы может стоять до или после названия)
    def addr_candidate(line):
        if re.search(r"площад[ьи][ \t]+\d+(?:[.,]\d+)?[ \t]*(?:м2|м²|кв\.?[ \t]*м)", line, re.I):
            return None
        m = ADDR_TYPE_FIRST.search(line) or ADDR_NAME_FIRST.search(line)
        if not m:
            return None
        cand = m.group(0).strip(" .,·|")
        if not re.search(r"\d", cand) or re.search(r"(?:м2|м²|кв\.?[ \t]*м)", cand, re.I):
            return None
        return cand

    addr = None
    for line in lines:
        cand = addr_candidate(line)
        if not cand:
            continue
        if not addr:
            addr = cand
        # строку с городом считаем главным адресом, а не адресом из блока «Похожие объявления»
        if re.search(r"Санкт-Петербург|СПб|Ленинград", line, re.I):
            addr = cand
            break
    if not addr:
        # фолбэк: первая строка, похожая на адрес
        for line in lines[:15]:
            if (re.search(r"\d", line) and len(line) < 90
                    and not re.search(r"₽|м²|м2|этаж|комнат|квартир|руб|млн|кв\.?\s*м|площад", line, re.I)):
                addr = line.strip(" .,·|")
                break
    if addr:
        addr = re.sub(r"^\s*(?:г\.?\s*)?(?:Санкт-Петербург|СПб|Ленинград)\s*[, ]\s*", "", addr, flags=re.I)
        addr = re.sub(r",?\s*(?:Санкт-Петербург|СПб|Ленинград)\s*$", "", addr, flags=re.I)
        addr = re.sub(r"\s{2,}", " ", addr).strip(" ,")
    d["addr"] = addr

    return d




def _norm_addr(addr):
    """Приводит адрес к одному виду: «ул. Маршала Захарова, 12 к2» → «улица маршала захарова 12к2»."""
    s = str(addr or "").replace("\u00a0", " ").lower().replace("ё", "е")
    s = re.sub(r"[«»\"']", "", s)
    s = re.sub(r"(?<![а-яa-z])ул\.?(?=\s|,|$)", "улица", s)
    s = re.sub(r"(?<![а-яa-z])просп\.?(?=\s|,|$)", "проспект", s)
    s = re.sub(r"(?<![а-яa-z])пр-т(?=\s|,|$)", "проспект", s)
    s = re.sub(r"(?<![а-яa-z])пр\.?(?=\s|,|$)", "проспект", s)
    s = re.sub(r"(?<![а-яa-z])пр-д(?=\s|,|$)", "проезд", s)
    s = re.sub(r"(?<![а-яa-z])наб\.?(?=\s|,|$)", "набережная", s)
    s = re.sub(r"(?<![а-яa-z])пер\.?(?=\s|,|$)", "переулок", s)
    s = re.sub(r"(?<![а-яa-z])б-р(?=\s|,|$)", "бульвар", s)
    s = re.sub(r"(?<![а-яa-z])бул\.?(?=\s|,|$)", "бульвар", s)
    s = re.sub(r"(?<![а-яa-z])бульв\.?(?=\s|,|$)", "бульвар", s)
    s = re.sub(r"(?<![а-яa-z])пл\.?(?=\s|,|$)", "площадь", s)
    s = re.sub(r"(?<![а-яa-z])ш\.?(?=\s|,|$)", "шоссе", s)
    s = re.sub(r"(?<![а-яa-z])д\.?\s*(?=\d)", "", s)
    s = re.sub(r"(?<![а-яa-z])(?:корп\.?|корпус)\s*(\d)", r"к\1", s)
    s = re.sub(r"(?<![а-яa-z])(?:стр\.?|строение)\s*(\d)", r"ст\1", s)
    s = re.sub(r"(?<![а-яa-z])(?:лит\.?|литера)\s*([а-яa-z])", r"лит\1", s)
    s = re.sub(r"(?<=\d)\s*к\.?\s*(?=\d)", "к", s)
    s = re.sub(r"(?<=\d)\s*ст\.?\s*(?=\d)", "ст", s)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*,\s*", " ", s)
    return s.strip(" ,")


def _addr_parts(addr):
    return [p.strip() for p in re.split(r"\s+/\s+", str(addr or "")) if p.strip()]


def _street_key(part):
    s = _norm_addr(part)
    s = re.sub(r"\s+\d+(?:/\d+)?[а-яa-z]?\d*(?:\s*(?:к|ст|лит)\s*[а-яa-z0-9]*)*\s*$", "", s)
    return s.strip(" ,")


def _house_num(part):
    s = _norm_addr(part)
    m = re.search(r"(\d+)(?:/\d+)?(?:[а-яa-z]\d*)?(?:\s*(?:к|ст|лит)\s*[а-яa-z0-9]*)*\s*$", s)
    return int(m.group(1)) if m else None


def _expand_build(s):
    s = re.sub(r"(?<=\d)к(\d+)", r" корпус \1", s)
    s = re.sub(r"(?<=\d)ст(\d+)", r" строение \1", s)
    s = re.sub(r"лит([а-яa-z])", r"литера \1", s)
    return s


def _strip_build(s):
    return re.sub(r"(?<=\d)(?:к\d+|ст\d+|лит[а-яa-z])", "", s)


_DB_INDEX = None


def _db_index():
    """Индекс домов из db.json: точные адреса и дома по названию улицы."""
    global _DB_INDEX
    if _DB_INDEX is not None:
        return _DB_INDEX
    exact, streets = {}, {}
    try:
        dbp = os.path.join(BASE, "db.json")
        if os.path.exists(dbp):
            db = json.load(open(dbp, encoding="utf-8"))
            for it in db.get("items", []):
                if it.get("lat") is None or it.get("lon") is None:
                    continue
                lat, lon = float(it["lat"]), float(it["lon"])
                for part in _addr_parts(it.get("addr")):
                    key = _norm_addr(part)
                    if key and key not in exact:
                        exact[key] = (lat, lon)
                    sk = _street_key(part)
                    if sk:
                        streets.setdefault(sk, []).append((_house_num(part), lat, lon))
    except Exception:
        pass
    _DB_INDEX = (exact, streets)
    return _DB_INDEX


def _nominatim(q):
    url = ("https://nominatim.openstreetmap.org/search?format=json&limit=1&accept-language=ru&q="
           + urllib.parse.quote(q))
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "geroev31-my-cards/1.0 (personal project)"})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read().decode("utf-8"))
        if d:
            return float(d[0]["lat"]), float(d[0]["lon"])
    except Exception:
        pass
    return None, None


def geocode(addr):
    """Координаты: сначала точное совпадение в db.json, затем Nominatim, затем дом на той же улице."""
    parts = _addr_parts(addr)
    exact, streets = _db_index()

    # 1. уже известный дом из базы — быстро и точно
    for part in parts:
        hit = exact.get(_norm_addr(part))
        if hit:
            return hit[0], hit[1], "из базы по адресу"

    # 2. OpenStreetMap: пробуем исходный адрес, нормализованный и с «корпус/строение»
    queries = []
    for part in parts:
        norm = _norm_addr(part)
        variants = [part, norm, _expand_build(norm), _strip_build(norm)]
        for v in variants:
            q = v.strip(" ,") + ", Санкт-Петербург"
            if q not in queries:
                queries.append(q)
    for idx, q in enumerate(queries[:6]):
        if idx:
            time.sleep(1.0)
        lat, lon = _nominatim(q)
        if lat is not None:
            return lat, lon, "через OpenStreetMap"

    # 3. запасной путь: дом на той же улице из базы (координаты приблизительные)
    for part in parts:
        cands = streets.get(_street_key(part))
        if not cands:
            continue
        house = _house_num(part)
        if house is not None:
            cands = sorted(cands, key=lambda c: abs((c[0] if c[0] is not None else house) - house))
        _, lat, lon = cands[0]
        return lat, lon, "по улице (приблизительно)"

    return None, None, ""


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
    geo_note = ""
    if d.get("lat") is None and d.get("addr"):
        d["lat"], d["lon"], geo_note = geocode(d["addr"])
        if d.get("lat") is not None:
            print("координаты найдены по адресу:", d["lat"], d["lon"], "—", geo_note)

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
        print("\nне хватает: координаты для адреса «%s» (не удалось определить; укажите --lat/--lon)" % d.get("addr"))
        return 1

    if not a.yes and not a.dry:
        ans = input("\nДобавить в категорию «Моё»? [Enter — да, n — нет]: ").strip().lower()
        if ans in ("n", "no", "н", "нет"):
            print("отменено")
            return 0

    cmd = [sys.executable, ADD, "--src", "my", "--promote",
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
    if "Отмечено как" in out:
        print("\nГотово: карточка отмечена как «Моё».")
        return 0
    if "уже есть" in out:
        print("такое объявление уже есть в базе")
        return 0
    if r.returncode == 0:
        print("\nГотово. Дальше: python scripts/build.py --fast, затем публикация.")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
