#!/usr/bin/env python3
"""Собирает index.html из data.json + свежих данных 2ГИС.
Пишет state.json (снимок цен) и changes.json (что изменилось с прошлого раза)."""
import json, math, os, re, sys, urllib.request, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC = os.path.join(ROOT, "scripts")
DATA = os.path.join(SC, "data.json")
STATE = os.path.join(SC, "state.json")
CHANGES = os.path.join(SC, "changes.json")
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
MAX_NEW = 6


def get(url, timeout=25):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def head_ok(url):
    try:
        req = urllib.request.Request(url, headers=UA, method="HEAD")
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status == 200
    except Exception:
        return False


def fetch_live():
    """{product_id: item} по актуальным объявлениям + общее количество."""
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
            attrs = {a["caption"]: a["value"] for a in (it["product"].get("attributes") or [])}
            b = it.get("building") or {}
            live[pid] = {
                "pid": pid,
                "price": it["offer"]["price"],
                "name": it["product"].get("name", ""),
                "addr": b.get("address_name", ""),
                "url": (it["offer"].get("url") or "").split("?")[0],
                "area": float(attrs.get("Общая площадь") or 0),
                "rooms": attrs.get("Количество комнат"),
                "img": (it["product"].get("images") or [None])[0],
                "recent": bool(it["offer"].get("is_recent")),
            }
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


def main():
    cards = load_json(DATA, [])
    old = load_json(STATE, {})
    live, total = fetch_live()
    if not live:
        print("no live data — ничего не меняю", file=sys.stderr)
        return 1

    updated = datetime.datetime.now(datetime.UTC) + datetime.timedelta(hours=3)
    stamp = updated.strftime("%d.%m.%Y %H:%M") + " МСК"

    changes = {"prices": [], "sold": [], "back": [], "new": []}
    for c in cards:
        c["photos"] = refresh_photos(c["cian"], c.get("photos") or [])
        item = live.get(c["pid"])
        was = (old.get("prices") or {}).get(c["pid"])
        if item:
            c["sold"] = False
            price = item["price"]
            if was and price != was:
                changes["prices"].append({"n": c["n"], "old": was, "new": price, "addr": c["addr"]})
            c["price"] = price
            c["ppm"] = round(price / c["area"])
        else:
            c["sold"] = True
            if was is not None:
                changes["sold"].append({"n": c["n"], "addr": c["addr"]})

    for pid, item in live.items():
        if pid in {c["pid"] for c in cards}:
            continue
        if (old.get("prices") or {}).get(pid) is None and pid not in (old.get("new") or []):
            if len(changes["new"]) < 20:
                changes["new"].append({"pid": pid, "price": item["price"], "addr": item["addr"], "url": item["url"]})

    curated = {c["pid"] for c in cards}
    new_pool = [v for k, v in live.items() if k not in curated and v["area"] > 0 and v.get("img")]
    seen_keys = set()
    unique_pool = []
    for v in sorted(new_pool, key=lambda x: x["price"] / x["area"]):
        key = (v["addr"], round(v["area"]), round(v["price"] / 10000))
        if key in seen_keys:
            continue
        seen_keys.add(key)
        unique_pool.append(v)
    new_pool = unique_pool
    new_pool.sort(key=lambda v: v["price"] / v["area"])
    new_lots = new_pool[:MAX_NEW]
    for n in new_lots:
        n["ppm"] = round(n["price"] / n["area"])

    cx, cy = deg2num(CLAT, CLON, Z)
    px0, py0 = cx - W / 2, cy - H / 2
    mpp = 156543.03392 * math.cos(math.radians(CLAT)) / (2 ** Z)

    def pct(lat, lon):
        x, y = deg2num(lat, lon, Z)
        return (x - px0) / W * 100, (y - py0) / H * 100

    tx, ty = pct(*TARGET)
    pts = [f"pt={TARGET[1]:.6f},{TARGET[0]:.6f},pm2rdm"]
    for c in cards:
        pts.append(f"pt={c['lon']:.6f},{c['lat']:.6f},pm2blm")
    map_url = ("https://static-maps.yandex.ru/1.x/?ll=" + f"{CLON:.5f},{CLAT:.5f}" +
               f"&z={Z}&l=map&size={W},{H}&lang=ru_RU&" + "&".join(pts))

    rings = []
    for m in (500, 1000, 1500):
        d = 2 * m / mpp
        rings.append(f'<div class="ring" style="left:{(tx - d/2/W*100):.2f}%;top:{(ty - d/2/H*100):.2f}%;'
                     f'width:{d/W*100:.2f}%;height:{d/H*100:.2f}%"></div>')

    marks = []
    for c in cards:
        l, t = pct(c["lat"], c["lon"])
        cls = "m green" if c["n"] <= 3 else "m"
        marks.append(f'<div class="{cls}" style="left:{l:.2f}%;top:{t:.2f}%">{c["n"]}</div>')
    marks.append(f'<div class="target" style="left:{tx:.2f}%;top:{ty:.2f}%"></div>'
                 f'<div class="tlabel" style="left:{(tx+2):.2f}%;top:{(ty-3):.2f}%">пр. Героев, 31</div>')

    body = []
    for c in cards:
        imgs = "".join(f'<img loading=lazy src="{u.replace(PREFIX, "")}">' for u in c["photos"])
        sold = ' sold' if c.get("sold") else ""
        soldtag = '<span class="soldtag">снято с продажи</span>' if c.get("sold") else ""
        body.append(f"""
    <article class="card{sold}">
      <div class="strip">{imgs}</div>
      <div class="body">
        <div class="row"><span class="num">{c['n']}</span><h3>{c['title']}</h3><span class="cnt">{len(c['photos'])} фото</span></div>
        <p class="addr">{c['addr']}</p>
        <div class="price">{c['price']/1e6:.2f} млн ₽<span class="ppm">{round(c['ppm']/1000)} тыс. ₽/м²</span>{soldtag}</div>
        <p class="meta">{c['floors']} · {c['walk']}</p>
        <div class="tags"><span class="tag">{c['repair']}</span><span class="tag2">{c['tag']}</span></div>
        <p class="why">{c['why']}</p>
        <a class="go" href="{c['url']}" target="_blank" rel="noopener">Объявление на ЦИАН →</a>
      </div>
    </article>""")

    newcards = []
    for n in new_lots:
        img = (n["img"] or "").replace("-1.jpg", "-2.jpg")
        area = f'{n["area"]:.0f} м²' if n["area"] else ""
        newcards.append(f"""
      <a class="nl" href="{n['url']}" target="_blank" rel="noopener">
        <img loading=lazy src="{img.replace(PREFIX, '')}" onerror="this.style.display='none'">
        <div class="nlb"><b>{n['price']/1e6:.2f} млн ₽</b><span>{n['name']}</span><i>{n['addr']}</i></div>
      </a>""")

    html = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8">
<base href="{PREFIX}">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow,noarchive">
<meta name="referrer" content="no-referrer">
<title>Квартиры до 10 млн ₽ рядом с пр. Героев 31</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;font-family:"Segoe UI",Roboto,Arial,sans-serif;background:#f6f8fa;color:#12202c}}
header{{background:#fff;border-bottom:1px solid #e2e8ee;padding:16px 16px 10px}}
h1{{margin:0 0 4px;font-size:19px;line-height:1.25}}
.sub{{color:#5c6b7a;font-size:12px;line-height:1.4}}
.chips{{display:flex;gap:6px;flex-wrap:wrap;margin-top:10px}}
.chip{{background:#eef3f7;border:1px solid #e2e8ee;border-radius:999px;padding:4px 9px;font-size:11.5px}}
.map{{position:relative;width:100%;aspect-ratio:{W}/{H};overflow:hidden;background:#e8eef3;border-bottom:1px solid #dbe3ea}}
.map>img{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
.ring{{position:absolute;border:1.5px solid rgba(220,70,70,.55);border-radius:50%}}
.m{{position:absolute;transform:translate(-50%,-50%);width:22px;height:22px;border-radius:50%;background:#2b6cb0;color:#fff;
   font-size:12px;font-weight:700;display:grid;place-items:center;border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.25)}}
.m.green{{background:#1f8a4c}}
.target{{position:absolute;transform:translate(-50%,-50%);width:9px;height:9px;border-radius:50%;background:#e34b4b;border:3px solid #fff}}
.tlabel{{position:absolute;background:#fff;border:1.5px solid #e34b4b;color:#b83838;font-size:11px;font-weight:600;
  padding:2px 6px;border-radius:6px;white-space:nowrap;transform:translateY(-50%)}}
.note{{font-size:11.5px;color:#5c6b7a;padding:8px 16px;background:#fff;border-bottom:1px solid #e2e8ee;line-height:1.4}}
main{{display:flex;flex-direction:column;gap:14px;padding:14px 12px 40px}}
.card{{background:#fff;border:1px solid #e2e8ee;border-radius:14px;overflow:hidden}}
.card.sold{{opacity:.55}}
.soldtag{{margin-left:8px;font-size:12px;font-weight:600;color:#b83838}}
.strip{{display:flex;gap:3px;overflow-x:auto;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch;background:#dfe6ec;height:210px}}
.strip img{{flex:0 0 88%;width:88%;height:100%;object-fit:cover;scroll-snap-align:center;display:block;cursor:zoom-in}}
.body{{padding:12px 14px 14px}}
.row{{display:flex;align-items:center;gap:8px}}
.num{{flex:0 0 24px;height:24px;border-radius:50%;background:#12202c;color:#fff;font-size:12px;font-weight:700;display:grid;place-items:center}}
h3{{margin:0;font-size:16px}}
.cnt{{margin-left:auto;font-size:11px;color:#5c6b7a;background:#eef3f7;border-radius:6px;padding:2px 6px;white-space:nowrap}}
.addr{{margin:3px 0 6px;color:#5c6b7a;font-size:12.5px}}
.price{{font-size:21px;font-weight:700;letter-spacing:-.02em}}
.ppm{{font-size:12px;font-weight:400;color:#5c6b7a;margin-left:7px}}
.meta{{margin:4px 0 6px;color:#5c6b7a;font-size:12.5px}}
.tags{{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px}}
.tag{{background:#e8f5ee;color:#14663a;border:1px solid #c4e6d3;border-radius:7px;padding:2px 8px;font-size:11.5px;font-weight:600}}
.tag2{{background:#eef3f7;color:#26404f;border-radius:7px;padding:2px 8px;font-size:11.5px}}
.why{{margin:0 0 10px;font-size:13px;line-height:1.5;color:#2b3f4d}}
.go{{display:inline-block;text-decoration:none;background:#12202c;color:#fff;padding:8px 13px;border-radius:9px;font-size:13px}}
h2.sec{{margin:8px 4px 0;font-size:16px}}
h2.sec span{{font-weight:400;color:#5c6b7a;font-size:12.5px}}
.newlist{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}
.nl{{background:#fff;border:1px solid #e2e8ee;border-radius:12px;overflow:hidden;text-decoration:none;color:inherit;display:block}}
.nl img{{width:100%;height:110px;object-fit:cover;display:block}}
.nlb{{padding:8px 10px;display:flex;flex-direction:column;gap:2px}}
.nlb b{{font-size:15px}}
.nlb span{{font-size:11.5px;color:#5c6b7a}}
.nlb i{{font-size:11px;color:#8a98a6;font-style:normal}}
footer{{color:#5c6b7a;font-size:11px;padding:0 16px 30px;line-height:1.5}}
.lb{{position:fixed;inset:0;background:#05090d;display:none;flex-direction:column;z-index:99}}
.lb.on{{display:flex}}
.lb .box{{flex:1;display:flex;overflow-x:auto;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch}}
.lb .box img{{flex:0 0 100%;width:100%;height:100%;object-fit:contain;scroll-snap-align:center;display:block}}
.lbx{{position:absolute;top:6px;right:8px;color:#fff;font-size:30px;line-height:1;padding:8px 12px;cursor:pointer}}
.lbnum{{position:absolute;bottom:16px;left:0;right:0;text-align:center;color:#cfd9e2;font-size:13px;pointer-events:none}}
</style></head>
<body>
<header>
  <h1>Квартиры с ремонтом до 10 млн ₽ рядом с пр. Героев, 31</h1>
  <div class="sub">Санкт-Петербург, Южно-Приморский · Балтийская жемчужина · данные 2ГИС (ЦИАН и Домклик), обновлено {stamp}</div>
  <div class="chips"><span class="chip">1,5 км пешком</span><span class="chip">до 10 млн ₽</span><span class="chip">{total or '—'} лотов в радиусе → 8 в шорт-листе</span></div>
</header>
<div class="map">
  <img src="{map_url}" alt="">
  {''.join(rings)}{''.join(marks)}
</div>
<div class="note">Карта: север сверху, кольца 500 м / 1 км / 1,5 км от пр. Героев, 31 (красная точка). Цифры — номера карточек. © Яндекс.Карты</div>
<main>{''.join(body)}
  <h2 class="sec">Свежие лоты рядом <span>— не в шорт-листе, лучшие по цене за метр</span></h2>
  <div class="newlist">{''.join(newcards)}</div>
</main>
<footer>Фото листаются влево-вправо; тап по фото — полноразмер. Источник: 2ГИС.Недвижимость, фото — CDN ЦИАН. Цены обновляются автоматически раз в сутки; снятые лоты помечаются.</footer>
<div id="lb" class="lb"><div class="box"></div><div class="lbx">&times;</div><div class="lbnum"></div></div>
<script>
(function(){{
var lb=document.getElementById("lb"),box=lb.querySelector(".box"),num=lb.querySelector(".lbnum"),pushed=false;
function upd(){{num.textContent=(Math.round(box.scrollLeft/box.clientWidth)+1)+" / "+box.children.length;}}
function close(){{lb.classList.remove("on");pushed=false;}}
box.addEventListener("scroll",upd);
document.querySelectorAll(".strip").forEach(function(st){{
[].forEach.call(st.children,function(im,i){{
im.addEventListener("click",function(){{
box.innerHTML="";
[].forEach.call(st.children,function(s){{var b=new Image();b.src=s.src.replace("-2.jpg","-1.jpg");box.appendChild(b);}});
lb.classList.add("on");
if(!pushed){{history.pushState({{lb:1}},"");pushed=true;}}
setTimeout(function(){{box.scrollLeft=i*box.clientWidth;upd();}},40);
}});
}});
}});
window.addEventListener("popstate",function(){{if(lb.classList.contains("on"))close();}});
function back(){{if(pushed){{history.back();}}else{{close();}}}}
lb.querySelector(".lbx").addEventListener("click",back);
var sx=0,sy=0,mv=false;
box.addEventListener("touchstart",function(e){{sx=e.touches[0].clientX;sy=e.touches[0].clientY;mv=false;}},{{passive:true}});
box.addEventListener("touchmove",function(e){{if(Math.abs(e.touches[0].clientX-sx)>8||Math.abs(e.touches[0].clientY-sy)>8)mv=true;}},{{passive:true}});
box.addEventListener("touchend",function(){{if(!mv)back();}});
}})();
</script>
</body></html>"""

    html = re.sub(r">\s+<", "><", html)
    open(OUT, "w", encoding="utf-8").write(html)
    json.dump(cards, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"ts": stamp, "prices": {c["pid"]: c["price"] for c in cards},
               "new": [n["pid"] for n in new_lots]}, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(changes, open(CHANGES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"saved {OUT} ({len(html.encode('utf-8'))} bytes), live={len(live)}, total={total}, "
          f"sold={sum(1 for c in cards if c['sold'])}, new={len(new_lots)}, "
          f"changes: prices={len(changes['prices'])} sold={len(changes['sold'])} new={len(changes['new'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
