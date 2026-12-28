#!/usr/bin/env python3
"""Собирает index.html: карта + карточка выбранной квартиры."""
import json, math, os, re, sys, urllib.request, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC = os.path.join(ROOT, "scripts")
DATA = os.path.join(SC, "data.json")
STATE = os.path.join(SC, "state.json")
CHANGES = os.path.join(SC, "changes.json")
TPL = os.path.join(SC, "template.html")
OUT = os.path.join(ROOT, "index.html")

UA = {"User-Agent": "Mozilla/5.0 (compatible; flat-list-bot/1.0)"}
API = ("https://market-backend.api.2gis.ru/5.0/realty/items?platform_code=34"
       "&category_ids=70241201812761646&point1=30.1263,59.8725&point2=30.1803,59.8455"
       "&locale=ru_RU&geometry=POLYGON((30.1263+59.8725,30.1803+59.8725,30.1803+59.8455,30.1263+59.8455,30.1263+59.8725))"
       "&price=,10000000&tip_pomeshcheniya=1067258717690367200&on_map=true&sort=price_asc")

TARGET = (59.8589707, 30.1532921)
Z, W, H = 14, 650, 450
CLAT, CLON = 59.8596, 30.1608
PREFIX = "https://images.cdn-cian.ru/images/"


def get(url, timeout=25):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def fetch_live():
    live, total, page = {}, None, 1
    while page <= 12:
        try:
            j = json.loads(get(f"{API}&page={page}&page_size=20"))
        except Exception as e:
            print("api error:", e, file=sys.stderr)
            break
        res = j.get("result") or {}
        total = res.get("total", total)
        items = res.get("items") or []
        for it in items:
            pid = (it.get("product") or {}).get("id")
            if not pid or not (it.get("offer") or {}).get("price"):
                continue
            live[pid] = {"pid": pid, "price": it["offer"]["price"]}
        if len(items) < 20:
            break
        page += 1
    return live, total


def refresh_photos(cid, have):
    try:
        html = get(f"https://spb.cian.ru/sale/flat/{cid}/")
    except Exception:
        return have
    urls = []
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            obj = json.loads(block)
        except Exception:
            continue
        for o in (obj if isinstance(obj, list) else [obj]):
            if isinstance(o, dict):
                for im in (o.get("image") or []):
                    u = im if isinstance(im, str) else (im or {}).get("url")
                    if u:
                        urls.append(u)
    urls = [u for u in dict.fromkeys(urls) if u.endswith("-1.jpg")]
    return [u.replace("-1.jpg", "-2.jpg") for u in urls] if len(urls) >= 3 else have


def deg2num(lat, lon, z):
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n
    r = math.radians(lat)
    y = (1.0 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2.0 * n
    return x * 256, y * 256


def load_json(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default


def _normalize_walker(svg):
    """Если положили простой SVG без уровней заливки — оборачиваем в них сами."""
    if "wf1" in svg:
        return svg
    if "<path" not in svg:
        return svg
    m = re.search(r'<path\b[^>]*?\bd="([^"]+)"', svg)
    vb = re.search(r'viewBox="([^"]+)"', svg)
    if not m or not vb:
        return svg
    d = m.group(1)
    try:
        _, _, w, h = [float(x) for x in vb.group(1).replace(",", " ").split()]
    except Exception:
        return svg
    mid = h * 0.40
    low = h * 0.62
    fills = ('<g clip-path="url(#wclip)">'
             f'<rect class="wf3" x="0" y="0" width="{w:g}" height="{h:g}"/>'
             f'<rect class="wf2" x="0" y="{mid:g}" width="{w:g}" height="{h-mid:g}"/>'
             f'<rect class="wf1" x="0" y="{low:g}" width="{w:g}" height="{h-low:g}"/>'
             '</g>')
    return ('<svg viewBox="0 0 %g %g" aria-hidden="true">'
            '<defs><clipPath id="wclip"><path d="%s"/></clipPath></defs>%s'
            '<path d="%s" fill="none" stroke="#12202c" stroke-width="%g"/></svg>'
            ) % (w, h, d, fills, d, max(2.0, h / 26.0))


def main():
    fast = "--fast" in sys.argv[1:]
    cards = load_json(DATA, [])
    _dbp = os.path.join(os.path.dirname(TPL), "db.json")
    _dbm = {}
    if os.path.exists(_dbp):
        _dbd = json.load(open(_dbp, encoding="utf-8"))
    _avp = os.path.join(os.path.dirname(_dbp), "avito_items.json")
    if os.path.exists(_avp):
        try:
            _extra = json.load(open(_avp, encoding="utf-8"))
        except Exception:
            _extra = []
        _byid = {str(i.get("id")): i for i in _dbd.get("items", [])}
        for _e in _extra:
            _eid = str(_e.get("id"))
            if _eid in _byid:
                # avito_items.json — канонический список ручных карточек: его правки
                # (включая перевод существующей карточки в «Моё») важнее копии в db.json
                _byid[_eid].update(_e)
            else:
                _dbd.setdefault("items", []).append(_e)
                _byid[_eid] = _e
    json.dump(_dbd, open(_dbp, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    # --- правило (16.12): квартиры в домах старше 2000 года в базу страницы не попадают ---
    # Год дома вычисляется здесь, до карты и счётчиков: у части записей он ещё не проставлен,
    # и только эвристика по описанию + распространение по адресу даёт тот год, что видит пользователь.
    # Где года нет — объявление ОСТАВЛЯЕМ (неизвестно != старше). Помечаем gone прямо в db.json.
    _CUTOFF_YEAR = 2000
    _YEAR_RE = [re.compile(r"год\s*постройки\s*[:\-]?\s*(19[2-9]\d|20[0-2]\d)", re.I),
                re.compile(r"\b(19[2-9]\d|20[0-2]\d)\s*(?:г\.|год|года|году)", re.I)]
    _y_houses = {}
    for _it in _dbd.get("items", []):
        if not _it.get("year"):
            _t = " ".join(str(v) for v in (_it.get("desc"), _it.get("text")) if isinstance(v, str))
            for _p in _YEAR_RE:
                _m = _p.search(_t)
                if _m:
                    _it["year"] = int(_m.group(1))
                    break
        _yy = _it.get("year")
        if _yy:
            try:
                _y_houses[str(_it.get("addr", "")).strip().lower()] = int(_yy)
            except Exception:
                pass
    for _it in _dbd.get("items", []):
        if not _it.get("year"):
            _yy = _y_houses.get(str(_it.get("addr", "")).strip().lower())
            if _yy:
                _it["year"] = _yy
    _removed_old = 0
    for _it in _dbd.get("items", []):
        _yy = _it.get("year")
        if not _yy:
            continue
        try:
            _yy = int(_yy)
        except Exception:
            continue
        if _yy < _CUTOFF_YEAR and _it.get("status") != "gone" and _it.get("src") != "my":
            _it["status"] = "gone"
            _it["gone_at"] = _it.get("gone_at") or datetime.datetime.now(datetime.UTC).date().isoformat()
            _removed_old += 1
    if _removed_old:
        json.dump(_dbd, open(_dbp, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print(f"removed-active-older-than-{_CUTOFF_YEAR}: {_removed_old} (marked gone)", flush=True)

    _dbm = {str(i["id"]): i for i in _dbd.get("items", [])}
    _act = [i for i in _dbm.values() if i.get("status") != "gone" and not i.get("dup") and i.get("lat")]
    map_items = []
    if _act:
        def _nrm(vals):
            lo, hi = min(vals), max(vals)
            return [0.5 if hi == lo else (v - lo) / (hi - lo) for v in vals]
        _d = _nrm([i["dist"] for i in _act])
        _p = _nrm([i["ppm"] for i in _act])
        _a = _nrm([i["area"] for i in _act])
        for k, i in enumerate(_act):
            i["_s"] = 1 * (1 - _d[k]) + 0.7 * (1 - _p[k]) + 0.35 * _a[k]
        _act.sort(key=lambda x: -x["_s"])
        map_items = _act[:10]
        for k, i in enumerate(map_items, 1):
            i["n"] = k
    import datetime as _dt
    _today = _dt.date.today()

    old = load_json(STATE, {})
    changes = {"prices": [], "sold": [], "new": []}

    if fast:
        live, total = None, None
        stamp = (old or {}).get("ts") or (datetime.datetime.now(datetime.UTC) + datetime.timedelta(hours=3)).strftime("%d.%m %H:%M")
        print("fast mode: без сети, данные из data.json")
    else:
        live, total = fetch_live()
        if not live:
            print("no live data — ничего не меняю", file=sys.stderr)
            return 1

        updated = datetime.datetime.now(datetime.UTC) + datetime.timedelta(hours=3)
        stamp = updated.strftime("%d.%m %H:%M")

        for c in cards:
            c["photos"] = refresh_photos(c["cian"], c.get("photos") or [])
            item = live.get(c["pid"])
            was = (old.get("prices") or {}).get(c["pid"])
            if item:
                c["sold"] = False
                if was and item["price"] != was:
                    changes["prices"].append({"n": c["n"], "old": was, "new": item["price"], "addr": c["addr"]})
                c["price"] = item["price"]
                c["ppm"] = round(item["price"] / c["area"])
            else:
                c["sold"] = True
                if was is not None:
                    changes["sold"].append({"n": c["n"], "addr": c["addr"]})

    cx, cy = deg2num(CLAT, CLON, Z)

    cx, cy = deg2num(CLAT, CLON, Z)
    px0, py0 = cx - W / 2, cy - H / 2
    mpp = 156543.03392 * math.cos(math.radians(CLAT)) / (2 ** Z)

    def pct(lat, lon):
        x, y = deg2num(lat, lon, Z)
        return (x - px0) / W * 100, (y - py0) / H * 100

    tx, ty = pct(*TARGET)
    pts = [f"pt={TARGET[1]:.6f},{TARGET[0]:.6f},pm2rdm"]
    for c in map_items:
        pts.append(f"pt={c['lon']:.6f},{c['lat']:.6f},pm2blm")
    map_url = ("https://static-maps.yandex.ru/1.x/?ll=" + f"{CLON:.5f},{CLAT:.5f}" +
               f"&z={Z}&l=map&size={W},{H}&lang=ru_RU&" + "&".join(pts))

    marks = []

    body = []
    for c in cards:
        ph = [u.replace(PREFIX, "") for u in c["photos"]]
        main_img = ph[0] if ph else ""
        thumbs = "".join(
            f'<img src="{u}" data-i="{i}" draggable="false" class="{"on" if i == 0 else ""}">' for i, u in enumerate(ph)
        )
        sold = ' sold' if c.get("sold") else ""
        soldtag = '<span class="soldtag">снято</span>' if c.get("sold") else ""
        _rec = _dbm.get(str(c["pid"])) or {}
        _age = None
        if _rec.get("first_seen"):
            try:
                _age = (_today - _dt.date.fromisoformat(_rec["first_seen"])).days
            except Exception:
                _age = None
        _hist = _rec.get("price_history") or []
        _drop = 0
        if len(_hist) >= 2:
            _prev = max(h["p"] for h in _hist[:-1])
            _drop = max(0, _prev - _hist[-1]["p"])
        _flags = ""
        if _age is not None and _age <= 7:
            _flags += '<span class="flag fresh">свежее</span>'
        elif _age is not None and _age > 60:
            _flags += f'<span class="flag old">долго висит ({_age} дн.)</span>'
        if _drop > 0:
            _flags += f'<span class="flag drop">подешевело на {round(_drop/1000)} тыс.</span>'

        photo_block = (
            f'<div class="photo"><img src="{main_img}" data-i="0" alt=""></div>\n'
            f'      <div class="thumbs">{thumbs}</div>'
        ) if ph else ""
        body.append(f"""
    <article class="card{sold}" data-n="{c['n']}">
      {photo_block}
      <div class="body">
        <div class="headrow">
          <div class="headtext"><h3>{c['title'].replace('.',',')}</h3>
          <p class="addr">{c['addr']}</p></div>
          <a class="go" href="{c['url']}" target="_blank" rel="noopener">ЦИАН→</a>
        </div>
        <div class="price">{str(round(c['price']/1e6,2)).replace('.',',')} млн ₽<span class="ppm">{round(c['ppm']/1000)} тыс. ₽/м²</span>{soldtag}</div>
        <p class="meta">{c['floors']} · {c['walk']}</p>
        <div class="tags"><span class="tag">{c['repair']}</span><span class="tag2">{c['tag']}</span></div>
        {_flags}
        <p class="why">{c['why']}</p>
      </div>
    </article>""")

    def _lerp(a, b, t):
        return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))

    def _color(v, lo, hi, higher_better):
        p = 0.5 if hi == lo else (v - lo) / (hi - lo)
        if not higher_better:
            p = 1 - p
        worst, mid, best = (249, 205, 205), (255, 243, 199), (197, 233, 199)
        return _lerp(worst, mid, p * 2) if p < 0.5 else _lerp(mid, best, (p - 0.5) * 2)

    def _color2(v, lo, hi, higher_better):
        p = 0.5 if hi == lo else (v - lo) / (hi - lo)
        if not higher_better:
            p = 1 - p
        worst, mid, best = (198, 92, 92), (196, 150, 66), (86, 152, 106)
        return _lerp(worst, mid, p * 2) if p < 0.5 else _lerp(mid, best, (p - 0.5) * 2)
    def _rgb(v, lo, hi, higher_better):
        c = _color(v, lo, hi, higher_better)
        return f"background:rgb({c[0]},{c[1]},{c[2]})"

    def _walk(t):
        rgb = f"rgb({t[0]},{t[1]},{t[2]})"
        return ('<svg class="walkico" viewBox="0 0 12 18" width="10" height="16" aria-hidden="true"><g fill="none" stroke="COLOR" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="6.9" cy="2.4" r="1.5" fill="COLOR" stroke="none"/><path d="M6.6 4.3 6.0 10.2"/><path d="M6.0 10.2 8.5 16.0"/><path d="M6.0 10.2 3.6 14.1"/><path d="M6.4 5.7 9.0 8.3"/><path d="M6.4 5.7 4.0 8.1"/></g></svg>'.replace("COLOR", rgb))

    metrics = [
        ("Оценка", [float(c["tag"].split()[-1].replace(",", ".")) for c in cards], True,
         lambda c: c["tag"].split()[-1]),
        ("мин", [int(c["walk"].split()[0]) for c in cards], False,
         lambda c: c["walk"].split()[0]),
        ("₽ за м²", [c["ppm"] / 1000 for c in cards], False,
         lambda c: str(round(c["ppm"] / 1000))),
        ("млн ₽", [c["price"] / 1e6 for c in cards], False,
         lambda c: str(round(c["price"] / 1e6, 2)).replace(".", ",")),
        ("м²", [c["area"] for c in cards], True,
         lambda c: f'{c["area"]:g}'.replace(".", ",")),
    ]

    head = "".join(f'<th data-n="{c["n"]}">{c["n"]}</th>' for c in cards)
    rows = []
    for title, vals, higher, fmt in metrics:
        lo, hi = min(vals), max(vals)
        cells = "".join(
            f'<td data-n="{c["n"]}" style="{_rgb(v, lo, hi, higher)}">{fmt(c)}</td>'
            for c, v in zip(cards, vals)
        )
        rows.append(f'<tr><th>{title}</th>{cells}</tr>')

    repair = "".join(
        f'<td data-n="{c["n"]}" style="background:{"rgb(197,233,199)" if c["repair"] != "Ремонт не указан" else "rgb(240,240,240)"}">'
        f'{"да" if c["repair"] != "Ремонт не указан" else "—"}</td>' for c in cards
    )
    rows.append(f'<tr><th>Ремонт</th>{repair}</tr>')
    floors = "".join(f'<td data-n="{c["n"]}">{str(c["floors"]).split()[0]}-й</td>' for c in cards)
    rows.append(f'<tr><th>Этаж</th>{floors}</tr>')

    table = (
        '<div class="cmpwrap"><table class="cmp cmp-t"><thead><tr><th></th>'
        + head + "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>"
    )

    geo = {
        "clat": CLAT, "clon": CLON, "z": Z, "dz": 15,
        "tlat": TARGET[0], "tlon": TARGET[1],
        "pts": [{"lat": i["lat"], "lon": i["lon"]} for i in _act],
    }

    _n_active = sum(1 for i in _dbm.values() if i.get("status") != "gone" and not i.get("dup"))
    import re as _re
    tpl = open(TPL, encoding="utf-8").read()
    sc = os.path.dirname(TPL)
    dbv = open(os.path.join(sc, "dbview.html"), encoding="utf-8").read()
    dbjs = open(os.path.join(sc, "dbview.js"), encoding="utf-8").read()
    _dbraw = json.loads(open(os.path.join(sc, "db.json"), encoding="utf-8").read())

    # --- ремонт: разметка по тексту объявления ---
    _NEG = ["без ремонта", "требует ремонта", "требуется ремонт", "нужен ремонт",
            "под отделку", "под ремонт", "черновая", "предчистовая", "без отделки",
            "голые стены", "не пригодна для проживания"]
    _COSM = ["косметический ремонт", "косметический", "жилое состояние", "требует косметического"]
    _EURO = ["евроремонт", "евро-ремонт", "дизайнерский", "дорогой ремонт", "свежий ремонт",
             "качественный ремонт", "ремонт от застройщика", "под ключ", "заезжай",
             "готова к заселению", "готовы к заселению", "в отличном состоянии",
             "современный ремонт", "стильный ремонт"]

    def _remont(it):
        t = " ".join(str(v) for v in (it.get("desc"), it.get("text")) if isinstance(v, str)).lower()
        if not t:
            return None
        neg = sum(1 for p in _NEG if p in t)
        cosm = sum(1 for p in _COSM if p in t)
        euro = sum(1 for p in _EURO if p in t)
        if neg and euro:
            euro = max(0, euro - 1)
        if euro > neg and euro >= cosm:
            return 3 if "дизайнер" in t else 2
        if neg > euro and neg >= cosm:
            return 0
        if cosm:
            return 1
        return None

    _manual = {}
    _mpath = os.path.join(sc, "remont_manual.json")
    if os.path.exists(_mpath):
        try:
            _manual = json.load(open(_mpath, encoding="utf-8"))
        except Exception:
            _manual = {}

    for _it in _dbraw.get("items", []):
        _lv = _remont(_it)
        _src = "text"
        if _manual.get(str(_it.get("id"))) is not None:
            _lv = int(_manual[str(_it.get("id"))])
            _src = "manual"
        if _lv is not None:
            _it["remont_level"] = _lv
            _it["remont_src"] = _src

    for _it in _dbraw.get("items", []):
        _it.pop("desc", None)
        _it.pop("kw", None)
        _h = _it.get("price_history")
        if _h and len(_h) > 2:
            _it["price_history"] = _h[-2:]
        _ph = _it.get("photos") or []
        if len(_ph) > 40:
            _it["photos"] = _ph[:40]

    # Ядро: всё, что нужно таблице/карте/фильтрам. Без фото и ссылок — они лениво.
    _core_keep = ("id", "addr", "area", "rooms", "floor", "floors_total", "price", "ppm", "dist", "walk",
                  "lat", "lon", "src", "original_src", "owner", "status", "dup", "first_seen", "last_seen",
                  "gone_at", "price_history", "remont_level", "recent")

    # --- год постройки и материал дома: из описания + уже известных полей ---
    import re as _re
    _MAT = _re.compile(r"(панельн\w*|кирпичн\w*|монолитн\w*|блочн\w*|деревянн\w*|сталинк\w*)", _re.I)
    _YEAR_PATTERNS = [
        _re.compile(r"год\s*постройки\s*[:\-]?\s*(19[2-9]\d|20[0-2]\d)", _re.I),
        _re.compile(r"\b(19[2-9]\d|20[0-2]\d)\s*(?:г\.|год|года|году)"),
    ]
    _MAT_NAMES = {"панельн": "панельный", "кирпичн": "кирпичный", "монолитн": "монолитный",
                  "блочн": "блочный", "деревянн": "деревянный", "сталинк": "сталинка"}

    def _house_meta(_it):
        _t = " ".join(str(v) for v in (_it.get("desc"), _it.get("text")) if isinstance(v, str))
        _y = _it.get("year")
        if not _y:
            for _p in _YEAR_PATTERNS:
                _m = _p.search(_t)
                if _m:
                    _y = int(_m.group(1))
                    break
        _mat = _it.get("material")
        if not _mat:
            _m = _MAT.search(_t)
            if _m:
                _w = _m.group(1).lower()
                for _k, _v in _MAT_NAMES.items():
                    if _w.startswith(_k):
                        _mat = _v
                        break
        return _y, _mat

    _houses = {}
    for _it in _dbraw.get("items", []):
        _y, _m = _house_meta(_it)
        if _y:
            _it["year"] = _y
        if _m:
            _it["material"] = _m
        if _y or _m:
            _houses[str(_it.get("addr", "")).strip().lower()] = {"year": _y, "material": _m}

    # распространяем сведения о доме на все квартиры этого адреса
    for _it in _dbraw.get("items", []):
        _k = str(_it.get("addr", "")).strip().lower()
        _h = _houses.get(_k)
        if not _h:
            continue
        if not _it.get("year") and _h.get("year"):
            _it["year"] = _h["year"]
        if not _it.get("material") and _h.get("material"):
            _it["material"] = _h["material"]

    _core_keep = _core_keep + ("year", "material")
    _core = {"meta": _dbraw.get("meta", {}), "items": []}
    _detail = {}
    for _it in _dbraw.get("items", []):
        _core["items"].append({k: _it[k] for k in _core_keep if k in _it})
        _d = {}
        if _it.get("photos"):
            _d["photos"] = _it["photos"]
        if _it.get("url"):
            _d["url"] = _it["url"]
        if _d:
            _detail[str(_it["id"])] = _d
    core_json = json.dumps(_core, ensure_ascii=False, separators=(",", ":"))
    open(os.path.join(sc, "dbdetail.json"), "w", encoding="utf-8").write(
        json.dumps(_detail, ensure_ascii=False, separators=(",", ":")))

    # Полная облегчённая копия (ядро + фото + ссылки) — для обратной совместимости:
    # старые закешированные index.html ещё грузят scripts/dbpage.json.
    _full_keep = _core_keep + ("photos", "url")
    _full = {"meta": _dbraw.get("meta", {}), "items": []}
    for _it in _dbraw.get("items", []):
        _full["items"].append({k: _it[k] for k in _full_keep if k in _it})
    open(os.path.join(sc, "dbpage.json"), "w", encoding="utf-8").write(
        json.dumps(_full, ensure_ascii=False, separators=(",", ":")))

    _icdir = os.path.join(os.path.dirname(sc), "icons")
    if not os.path.isdir(_icdir):
        _icdir = os.path.join(sc, "icons")
    _icons = {}
    if os.path.isdir(_icdir):
        for _n in sorted(os.listdir(_icdir)):
            if _n.endswith(".svg"):
                _icons[_n[:-4]] = open(os.path.join(_icdir, _n), encoding="utf-8").read()
    # пешеход вставляется как есть, без авто-обводки и уровней заливки
    dbv = dbv.replace("__ICON_EQ__", _icons.get("equalizer", ""))
    icons_js = "window.ICONS=" + json.dumps(_icons, ensure_ascii=False) + ";\n"
    dbjs = icons_js + "window.G31DB=" + core_json + ";\n" + dbjs
    dbv = dbv.replace("__DBJS__", dbjs)
    _parts = dbv.split("<!--SPLIT-->")
    tpl = tpl.replace("__DBTOP__", _parts[0])
    tpl = tpl.replace("__DBBOTTOM__", _parts[1] if len(_parts) > 1 else "")
    _pretty = f"{_n_active} кв. на {stamp} МСК"
    tpl = _re.sub(r"<title>.*?</title>", f"<title>{_pretty}</title>", tpl, flags=_re.S)
    html = (tpl
            .replace("__MAPURL__", map_url)
            .replace("__MARKERS__", "".join(marks))
            .replace("__TABLE__", table)
            .replace("__CARDS__", "".join(body))
            .replace("__STAMP__", stamp)
            .replace("__DBVER__", stamp.replace(" ", "_").replace(":", "-"))
            .replace("__N__", str(len(cards)))
            .replace("__TOTAL__", str(total or "—"))
            .replace("__TX__", f"{tx:.2f}")
            .replace("__TY__", f"{ty:.2f}")
            .replace("__GEO__", json.dumps(geo, ensure_ascii=False)))

    open(OUT, "w", encoding="utf-8").write(html)
    _dp = os.path.join(os.path.dirname(OUT), "design.html")
    if os.path.exists(_dp):
        _ds = open(_dp, encoding="utf-8").read()
        if "__ICONS_JSON__" in _ds:
            _ds = _ds.replace("__ICONS_JSON__", json.dumps(_icons, ensure_ascii=False))
            open(_dp, "w", encoding="utf-8").write(_ds)

    # Мастерская иконок (icons.html, lab.html) удалена 01.12; блок, который собирал эти страницы,
    # но никуда их не записывал, убран 13.12.
    if not fast:
        json.dump(cards, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump({"ts": stamp, "prices": {c["pid"]: c["price"] for c in cards if not c.get("sold")}}, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(changes, open(CHANGES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"saved {OUT} ({len(html.encode('utf-8'))} bytes), live={len(live) if live else 0}, total={total}, "
          f"sold={sum(1 for c in cards if c['sold'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
