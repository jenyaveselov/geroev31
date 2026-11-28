#!/usr/bin/env python3
"""Собирает index.html: карта + одна выбранная квартира, переключение по меткам и свайпам."""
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


def main():
    cards = load_json(DATA, [])
    old = load_json(STATE, {})
    live, total = fetch_live()
    if not live:
        print("no live data — ничего не меняю", file=sys.stderr)
        return 1

    updated = datetime.datetime.now(datetime.UTC) + datetime.timedelta(hours=3)
    stamp = updated.strftime("%d.%m %H:%M")
    changes = {"prices": [], "sold": [], "new": []}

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
        marks.append(f'<button class="m" data-n="{c["n"]}" style="left:{l:.2f}%;top:{t:.2f}%">{c["n"]}</button>')
    marks.append(f'<div class="target" style="left:{tx:.2f}%;top:{ty:.2f}%"></div>')

    body = []
    for c in cards:
        imgs = "".join(f'<img loading=lazy src="{u.replace(PREFIX, "")}">' for u in c["photos"])
        sold = ' sold' if c.get("sold") else ""
        soldtag = '<span class="soldtag">снято</span>' if c.get("sold") else ""
        body.append(f"""
    <article class="card{sold}" data-n="{c['n']}">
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

    html = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8">
<base href="{PREFIX}">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow,noarchive">
<meta name="referrer" content="no-referrer">
<title>Квартиры у пр. Героев, 31</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;font-family:"Segoe UI",Roboto,Arial,sans-serif;background:#eef2f6;color:#12202c}}
.map{{position:relative;width:100%;aspect-ratio:{W}/{H};overflow:hidden;background:#e8eef3}}
.map>img{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
.ring{{position:absolute;border:1.5px solid rgba(220,70,70,.55);border-radius:50%;pointer-events:none}}
.m{{position:absolute;transform:translate(-50%,-50%);width:34px;height:34px;border-radius:50%;background:#2b6cb0;color:#fff;
   font:700 13px/1 "Segoe UI",Arial;border:2px solid #fff;box-shadow:0 1px 5px rgba(0,0,0,.3);cursor:pointer;padding:0}}
.m.on{{background:#1f8a4c;transform:translate(-50%,-50%) scale(1.22);z-index:3}}
.target{{position:absolute;transform:translate(-50%,-50%);width:9px;height:9px;border-radius:50%;background:#e34b4b;border:3px solid #fff;pointer-events:none}}
.badge{{position:absolute;left:8px;top:8px;background:rgba(255,255,255,.92);border-radius:999px;padding:5px 10px;
   font-size:11px;color:#43525f;box-shadow:0 1px 4px rgba(0,0,0,.15)}}
main{{display:flex;flex-direction:column;gap:12px;padding:12px 10px 28px;touch-action:pan-y}}
.card{{display:none;background:#fff;border:1px solid #e2e8ee;border-radius:14px;overflow:hidden}}
.card.on{{display:block}}
.card.sold{{opacity:.6}}
.soldtag{{margin-left:8px;font-size:12px;font-weight:600;color:#b83838}}
.strip{{display:flex;gap:3px;overflow-x:auto;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch;background:#dfe6ec;height:220px}}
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
.pager{{text-align:center;color:#7b8894;font-size:12px}}
footer{{color:#7b8894;font-size:10.5px;padding:0 14px 24px;line-height:1.45}}
.lb{{position:fixed;inset:0;background:#05090d;display:none;flex-direction:column;z-index:99}}
.lb.on{{display:flex}}
.lb .box{{flex:1;display:flex;overflow-x:auto;scroll-snap-type:x mandatory;-webkit-overflow-scrolling:touch}}
.lb .box img{{flex:0 0 100%;width:100%;height:100%;object-fit:contain;scroll-snap-align:center;display:block}}
.lbx{{position:absolute;top:6px;right:8px;color:#fff;font-size:30px;line-height:1;padding:8px 12px;cursor:pointer}}
.lbnum{{position:absolute;bottom:16px;left:0;right:0;text-align:center;color:#cfd9e2;font-size:13px;pointer-events:none}}
</style></head>
<body>
<div class="map">
  <img src="{map_url}" alt="">
  {''.join(rings)}{''.join(marks)}
  <div class="badge">данные {stamp} МСК</div>
</div>
<main>
  {''.join(body)}
  <div class="pager" id="pager">1 / {len(cards)} · свайп влево-вправо</div>
</main>
<footer>Источник: 2ГИС.Недвижимость, фото — CDN ЦИАН, карта — © Яндекс.Карты. Цены обновляются раз в сутки.</footer>
<div id="lb" class="lb"><div class="box"></div><div class="lbx">&times;</div><div class="lbnum"></div></div>
<script>
(function(){{
var cards=[].slice.call(document.querySelectorAll(".card")),
    marks=[].slice.call(document.querySelectorAll(".m")),
    pager=document.getElementById("pager"),cur=-1;

function setHash(n){{
  try{{ if(location.hash!=="#"+n) history.pushState({{n:n}},"","#"+n); }}catch(e){{}}
}}
function select(n,addHistory){{
  n=Math.max(0,Math.min(cards.length-1,n));
  if(n===cur)return;
  cur=n;
  cards.forEach(function(c,i){{c.classList.toggle("on",i===cur);}});
  marks.forEach(function(m,i){{m.classList.toggle("on",i===cur);}});
  pager.textContent=(cur+1)+" / "+cards.length+" · свайп влево-вправо";
  if(addHistory)setHash(cur+1);
}}
marks.forEach(function(m,i){{m.addEventListener("click",function(){{select(i,true);cards[i].scrollIntoView({{block:"nearest",behavior:"smooth"}});}});}});

var sx=0,sy=0,sw=false;
document.querySelector("main").addEventListener("touchstart",function(e){{
  if(e.target.closest(".strip")){{sw=false;return;}}
  sx=e.touches[0].clientX;sy=e.touches[0].clientY;sw=true;
}},{{passive:true}});
document.querySelector("main").addEventListener("touchend",function(e){{
  if(!sw)return;sw=false;
  var dx=e.changedTouches[0].clientX-sx,dy=e.changedTouches[0].clientY-sy;
  if(Math.abs(dx)>45&&Math.abs(dx)>Math.abs(dy)){{select(cur+(dx<0?1:-1),true);}}
}},{{passive:true}});

function fromHash(){{
  var n=parseInt((location.hash||"").replace("#",""),10);
  return isNaN(n)?0:n-1;
}}
select(fromHash(),false);
window.addEventListener("popstate",function(){{
  if(lb.classList.contains("on")){{lp=false;lb.classList.remove("on");return;}}
  select(fromHash(),false);
}});

var lb=document.getElementById("lb"),box=lb.querySelector(".box"),num=lb.querySelector(".lbnum"),lp=false;
function upd(){{num.textContent=(Math.round(box.scrollLeft/box.clientWidth)+1)+" / "+box.children.length;}}
box.addEventListener("scroll",upd);
document.querySelectorAll(".strip").forEach(function(st){{
[].forEach.call(st.children,function(im,i){{
im.addEventListener("click",function(){{
box.innerHTML="";
[].forEach.call(st.children,function(s){{var b=new Image();b.src=s.src.replace("-2.jpg","-1.jpg");box.appendChild(b);}});
lb.classList.add("on");
try{{history.pushState({{lb:1}},"");lp=true;}}catch(e){{lp=false;}}
setTimeout(function(){{box.scrollLeft=i*box.clientWidth;upd();}},40);
}});
}});
}});
function closeLb(){{ if(lp){{history.back();}} else {{lb.classList.remove("on");}} }}
lb.querySelector(".lbx").addEventListener("click",closeLb);
var lx=0,ly=0,lm=false;
box.addEventListener("touchstart",function(e){{lx=e.touches[0].clientX;ly=e.touches[0].clientY;lm=false;}},{{passive:true}});
box.addEventListener("touchmove",function(e){{if(Math.abs(e.touches[0].clientX-lx)>8||Math.abs(e.touches[0].clientY-ly)>8)lm=true;}},{{passive:true}});
box.addEventListener("touchend",function(){{if(!lm)closeLb();}});
}})();
</script>
</body></html>"""

    html = re.sub(r">\s+<", "><", html)
    open(OUT, "w", encoding="utf-8").write(html)
    json.dump(cards, open(DATA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"ts": stamp, "prices": {c["pid"]: c["price"] for c in cards}}, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(changes, open(CHANGES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"saved {OUT} ({len(html.encode('utf-8'))} bytes), live={len(live)}, total={total}, "
          f"sold={sum(1 for c in cards if c['sold'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
