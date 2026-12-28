#!/usr/bin/env python3
"""Добавить объявление вручную — например, найденное на Авито у собственника.

Пример:
  python scripts/add_manual.py --src yandex --addr "улица Маршала Захарова, 12 к2" --area 44.8 \
      --price 8820000 --floor 4 --floors 18 --rooms 1 \
      --url "https://www.avito.ru/..." --lat 59.8561 --lon 30.1473 --photos "https://..." 
"""
import argparse, datetime, hashlib, json, math, os, sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "db.json")
TARGET = (59.8589707, 30.1532921)  # пр. Героев, 31


def hav(a, b):
    r = 6371000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp = p2 - p1
    dl = math.radians(b[1] - a[1])
    x = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(x))


def mark_dups(items):
    groups = {}
    for it in items:
        if it.get("status") == "gone":
            continue
        it.pop("dup", None)
        key = (it.get("addr"), round(float(it.get("area") or 0), 1), str(it.get("floor")), int(it["price"]))
        groups.setdefault(key, []).append(it)
    for v in groups.values():
        if len(v) < 2:
            continue
        v.sort(key=lambda x: (-len(x.get("photos") or []), x.get("first_seen") or "9999"))
        for x in v[1:]:
            x["dup"] = v[0]["id"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--addr", required=True)
    p.add_argument("--area", type=float, required=True)
    p.add_argument("--price", type=float, required=True)
    p.add_argument("--floor", type=int, default=None)
    p.add_argument("--floors", type=int, default=None)
    p.add_argument("--rooms", type=int, default=None)
    p.add_argument("--url", default="")
    p.add_argument("--lat", type=float, default=None)
    p.add_argument("--lon", type=float, default=None)
    p.add_argument("--dist", type=float, default=None)
    p.add_argument("--walk", type=int, default=None)
    p.add_argument("--photos", default="")
    p.add_argument("--src", default="avito")
    p.add_argument("--note", default="")
    p.add_argument("--owner", action="store_true")
    p.add_argument("--promote", action="store_true",
                   help="если такое объявление уже есть, отметить его как «Моё» (src=my)")
    a = p.parse_args()

    db = json.load(open(DB, encoding="utf-8"))
    items = db.setdefault("items", [])
    today = datetime.date.today().isoformat()

    for it in items:
        if it.get("status") == "gone":
            continue
        if (it.get("addr") == a.addr
                and abs(float(it.get("area") or 0) - a.area) < 0.15
                and str(it.get("floor")) == str(a.floor)
                and abs(float(it["price"]) - a.price) <= a.price * 0.01):
            if a.promote and it.get("src") != "my":
                it["original_src"] = it.get("original_src") or it.get("src") or ""
                it["src"] = "my"
                extra = os.path.join(BASE, "avito_items.json")
                try:
                    lst = json.load(open(extra, encoding="utf-8"))
                except Exception:
                    lst = []
                lst = [x for x in lst if x.get("id") != it["id"]]
                lst.append(dict(it))
                json.dump(lst, open(extra, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
                db.setdefault("meta", {})["updated_at"] = today
                json.dump(db, open(DB, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
                print("Отмечено как «Моё»:", it["id"])
                return
            print("Такое объявление уже есть:", it["id"], it.get("url", ""))
            return

    dist = a.dist
    if dist is None and a.lat is not None and a.lon is not None:
        dist = round(hav(TARGET, (a.lat, a.lon)))
    if dist is None:
        dist = 0
    walk = a.walk if a.walk is not None else max(1, int(round(dist / 80.0)))
    rooms = a.rooms if a.rooms is not None else max(0, int(round(a.area / 25.0)))

    raw = (a.addr + str(a.area) + str(a.floor) + str(int(a.price))).encode("utf-8")
    item = {
        "id": "man_" + hashlib.sha1(raw).hexdigest()[:10],
        "addr": a.addr,
        "area": a.area,
        "rooms": rooms,
        "floor": a.floor,
        "floors_total": a.floors,
        "price": int(a.price),
        "ppm": round(a.price / a.area, 1),
        "dist": int(dist),
        "walk": walk,
        "lat": a.lat,
        "lon": a.lon,
        "url": a.url,
        "photos": [x.strip() for x in a.photos.split(",") if x.strip()],
        "first_seen": today,
        "last_seen": today,
        "status": "active",
        "miss": 0,
        "price_history": [{"p": int(a.price), "d": today}],
        "src": a.src,
        "owner": bool(a.owner),
        "desc": a.note,
    }
    items.append(item)
    mark_dups(items)

    extra = os.path.join(BASE, "avito_items.json")
    try:
        lst = json.load(open(extra, encoding="utf-8"))
    except Exception:
        lst = []
    lst = [x for x in lst if x.get("id") != item["id"]]
    lst.append(item)
    json.dump(lst, open(extra, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    db.setdefault("meta", {})["updated_at"] = today
    json.dump(db, open(DB, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("Добавлено:", item["id"])
    print("  %s | %.1f m2 | %s | %.2f mln | %d m" % (a.addr, a.area, ("%s et." % a.floor) if a.floor else "floor ?", round(a.price / 1e6, 2), dist))
    print("Дальше: python scripts/build.py --fast  →  публикация")


if __name__ == "__main__":
    main()
