#!/usr/bin/env python3
"""Собирает все объявления в радиусе и мёржит в db.json, сохраняя историю."""
import datetime, json, math, os, re, sys, urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "db.json")
TARGET = (59.8589707, 30.1532921)
UA = {"User-Agent": "Mozilla/5.0 (compatible; flat-list-bot/1.0)"}
LAT_D, LON_D = 0.045, 0.080
P1 = f"{TARGET[1]-LON_D:.4f},{TARGET[0]+LAT_D:.4f}"
P2 = f"{TARGET[1]+LON_D:.4f},{TARGET[0]-LAT_D:.4f}"
GEO = (f"POLYGON(({TARGET[1]-LON_D}+{TARGET[0]+LAT_D},{TARGET[1]+LON_D}+{TARGET[0]+LAT_D},"
       f"{TARGET[1]+LON_D}+{TARGET[0]-LAT_D},{TARGET[1]-LON_D}+{TARGET[0]-LAT_D},"
       f"{TARGET[1]-LON_D}+{TARGET[0]+LAT_D}))")
API = ("https://market-backend.api.2gis.ru/5.0/realty/items?platform_code=34"
       "&category_ids=70241201812761646"
       f"&point1={P1}&point2={P2}&locale=ru_RU&geometry={GEO}"
       "&tip_pomeshcheniya=1067258717690367200&on_map=true&sort=price_asc")

BANDS = [(0, 2_000_000), (2_000_000, 4_000_000), (4_000_000, 6_000_000),
         (6_000_000, 7_500_000), (7_500_000, 9_000_000), (9_000_000, 10_500_000),
         (10_500_000, 12_000_000), (12_000_000, 13_500_000), (13_500_000, 15_000_000)]

PRESETS = [
    {"name": "Стандарт", "w": {"dist": 45, "ppm": 25, "area": 15, "remont": 10, "floor": 5}},
    {"name": "Рядом", "w": {"dist": 65, "ppm": 15, "area": 10, "remont": 7, "floor": 3}},
    {"name": "Подешевле", "w": {"dist": 20, "ppm": 55, "area": 15, "remont": 7, "floor": 3}},
    {"name": "Метраж", "w": {"dist": 20, "ppm": 20, "area": 50, "remont": 7, "floor": 3}},
]

KW = re.compile(r"ремонт|отделк|заезжай|под ключ|готова к", re.I)
NEG = re.compile(r"без ремонта|требуется ремонт|под отделку", re.I)


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.load(r)


def dist(lat, lon):
    R = 6371000
    dlat = math.radians(lat - TARGET[0])
    dlon = math.radians(lon - TARGET[1])
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(TARGET[0])) * math.cos(math.radians(lat)) * math.sin(dlon / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def fetch_all():
    found = {}
    for lo, hi in BANDS:
        page = 1
        while page <= 40:
            try:
                j = get(f"{API}&price={lo},{hi}&page={page}&page_size=20")
            except Exception as e:
                print("ошибка запроса", lo, hi, page, e, file=sys.stderr)
                break
            batch = (j.get("result") or {}).get("items") or []
            for it in batch:
                p = it.get("product") or {}
                o = it.get("offer") or {}
                b = it.get("building") or {}
                attrs = {a["caption"]: a["value"] for a in (p.get("attributes") or [])}
                area = float(attrs.get("Общая площадь") or 0)
                price = o.get("price")
                lat, lon = b.get("lat"), b.get("lon")
                if not area or not price or not lat:
                    continue
                found[p.get("id")] = {
                    "id": str(p.get("id")),
                    "addr": b.get("address_name") or "",
                    "area": area,
                    "rooms": attrs.get("Количество комнат"),
                    "floor": attrs.get("Этаж"),
                    "price": price,
                    "lat": lat, "lon": lon,
                    "dist": round(dist(lat, lon)),
                    "url": (o.get("url") or "").split("?")[0],
                    "text": (p.get("description") or "")[:1200],
                    "photos": (p.get("images") or []),
                    "name": p.get("name") or "",
                    "recent": bool(o.get("is_recent")),
                }
            if len(batch) < 20:
                break
            page += 1
        print(f"  диапазон {lo//1000000}-{hi//1000000} млн: всего {len(found)}", flush=True)
    return found


def describe(it):
    ppm = round(it["price"] / it["area"])
    walk = max(3, round(it["dist"] * 1.32 / 78))
    pros, cons = [], []
    low = (it["text"] or "").lower()
    if it["dist"] <= 900:
        pros.append("пешком до цели")
    if it["area"] >= 55:
        pros.append("много места")
    if KW.search(low) and not NEG.search(low):
        pros.append("ремонт в описании")
    if str(it.get("floor") or "").isdigit() and int(it["floor"]) > 1:
        pros.append(f'{it["floor"]}-й этаж')
    if it["dist"] > 2000:
        cons.append("далеко от цели")
    if str(it.get("floor") or "") == "1":
        cons.append("первый этаж")
    if NEG.search(low):
        cons.append("нужен ремонт")
    if it["area"] < 42:
        cons.append("площадь небольшая")
    it["ppm"] = ppm
    it["walk"] = walk
    it["desc"] = {"pros": pros[:3], "cons": cons[:3],
                  "text": f'{round(ppm/1000)} тыс. ₽/м² · {it["dist"]} м до пр. Героев, 31 · {it["area"]:g} м²'}
    return it


def main():
    today = datetime.datetime.now(datetime.UTC).date().isoformat()
    old = {"items": [], "meta": {}}
    if os.path.exists(DB):
        old = json.load(open(DB, encoding="utf-8"))
    was = {i["id"]: i for i in old.get("items", [])}

    print("тяну рынок…", flush=True)
    found = fetch_all()
    print("найдено:", len(found))

    items = []
    for pid, it in found.items():
        it = describe(it)
        prev = was.get(pid)
        if prev:
            it["first_seen"] = prev.get("first_seen", today)
            it["miss"] = 0
            it["status"] = "active"
            hist = prev.get("price_history") or []
            if hist and hist[-1].get("p") != it["price"]:
                hist.append({"d": today, "p": it["price"]})
            elif not hist:
                hist = [{"d": today, "p": it["price"]}]
            it["price_history"] = hist[-20:]
            it["gone_at"] = None
        else:
            it["first_seen"] = today
            it["miss"] = 0
            it["status"] = "active"
            it["price_history"] = [{"d": today, "p": it["price"]}]
            it["gone_at"] = None
        if prev and prev.get("src"):
            it["src"] = prev["src"]
        else:
            _u = it.get("url") or ""
            if "cian.ru" in _u:
                it["src"] = "cian"
            elif "domclick.ru" in _u:
                it["src"] = "domclick"
            elif "yandex.ru" in _u:
                it["src"] = "yandex"
            else:
                it["src"] = "2gis"
        if prev and prev.get("original_src"):
            it["original_src"] = prev["original_src"]
        it["last_seen"] = today
        items.append(it)

    # канонический список ручных/авито-объявлений: правки и удаления в avito_items.json должны
    # доходить до базы (раньше копия из db.json побеждала и список был «только для чтения»)
    _avp = os.path.join(BASE, "avito_items.json")
    _manual = {}
    if os.path.exists(_avp):
        try:
            for _e in json.load(open(_avp, encoding="utf-8")):
                _manual[str(_e.get("id"))] = _e
        except Exception:
            _manual = {}

    for pid, prev in was.items():
        if pid in found:
            continue
        if prev.get("src") in ("avito", "manual", "yandex", "my"):
            cur = _manual.get(str(pid))
            if cur is not None:
                items.append(dict(cur))
            else:
                prev = dict(prev)
                prev["status"] = "gone"
                prev["gone_at"] = prev.get("gone_at") or today
                items.append(prev)
            continue
        prev = dict(prev)
        prev["miss"] = int(prev.get("miss") or 0) + 1
        if prev["miss"] >= 2 and prev.get("status") != "gone":
            prev["status"] = "gone"
            prev["gone_at"] = today
        items.append(prev)

    _have = {str(i.get("id")) for i in items}
    for _e in _manual.values():
        if str(_e.get("id")) not in _have:
            items.append(_e)
            _have.add(str(_e.get("id")))

    _groups = {}
    for it in items:
        if it.get("status") == "gone":
            continue
        it.pop("dup", None)
        _key = (it.get("addr"), round(float(it.get("area") or 0), 1), str(it.get("floor")), int(it["price"]))
        _groups.setdefault(_key, []).append(it)
    for _v in _groups.values():
        if len(_v) < 2:
            continue
        _v.sort(key=lambda x: (-len(x.get("photos") or []), x.get("first_seen") or "9999"))
        for _x in _v[1:]:
            _x["dup"] = _v[0]["id"]

    db = {
        "meta": {
            "updated_at": today,
            "target": {"lat": TARGET[0], "lon": TARGET[1], "name": "пр. Героев, 31"},
            "radius_m": 6500,
            "max_price": 15_000_000,
            "presets": PRESETS,
        },
        "items": items,
    }
    json.dump(db, open(DB, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    active = sum(1 for i in items if i.get("status") == "active")
    gone = len(items) - active
    print(f"db.json: всего {len(items)}, активных {active}, выбывших {gone}, "
          f"{os.path.getsize(DB)/1024:.0f} КБ")


if __name__ == "__main__":
    main()
