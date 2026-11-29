
(function () {
  var CRITS = [
    { k: 'dist', name: 'Близость' },
    { k: 'ppm', name: '₽/метр' },
    { k: 'area', name: 'Площадь' }
  ];
  var LEVELS = [
    { v: 0, name: 'Не важно', w: 0 },
    { v: 1, name: 'Существенно', w: 0.35 },
    { v: 2, name: 'Важно', w: 0.7 },
    { v: 3, name: 'Очень важно', w: 1 }
  ];
  var DEFAULTS = { dist: 3, ppm: 2, area: 1 };
  var WALK_PATH = 'M 43.996094 9 C 40.144531 9 37 12.144531 37 16 C 37 19.851563 40.144531 23 43.996094 23 C 47.855469 23 51 19.851563 51 16 C 51 12.148438 47.855469 9 43.996094 9 Z M 43.996094 11 C 46.773438 11 49 13.226563 49 16 C 49 18.769531 46.773438 21 43.996094 21 C 41.226563 21 39 18.769531 39 16 C 39 13.226563 41.226563 11 43.996094 11 Z M 37.015625 24 C 34.828125 24 32.714844 24.796875 31.074219 26.238281 L 26.699219 30.089844 C 25.859375 30.828125 25.289063 31.824219 25.082031 32.925781 C 24.792969 34.5 24.292969 37.179688 23.867188 39.484375 C 23.652344 40.640625 23.457031 41.699219 23.3125 42.484375 C 23.238281 42.875 23.179688 43.195313 23.136719 43.425781 C 23.09375 43.65625 23.078125 43.730469 23.0625 43.839844 C 23.007813 44.183594 23.003906 44.515625 23.003906 44.515625 C 23.003906 44.53125 23.003906 44.546875 23.003906 44.5625 C 23.039063 46.453125 24.601563 48 26.5 48 C 27.957031 48 29.214844 47.097656 29.734375 45.820313 C 29.746094 45.800781 29.867188 45.550781 29.933594 45.183594 C 29.9375 45.152344 30.398438 42.664063 30.84375 40.28125 C 31.25 38.074219 31.597656 36.207031 31.65625 35.894531 L 34.046875 33.894531 L 32.191406 42.507813 C 32.0625 43.101563 32.007813 43.703125 32.011719 44.300781 L 32.011719 44.304688 C 31.992188 44.355469 31.976563 44.410156 31.964844 44.464844 L 29.546875 54.996094 L 22.726563 64.703125 C 22.605469 64.871094 22.542969 65.074219 22.546875 65.28125 C 22.277344 65.816406 22 66.359375 22 67 C 22 69.199219 23.800781 71 26 71 C 27.171875 71 28.175781 70.425781 28.90625 69.617188 C 29.054688 69.542969 29.179688 69.433594 29.273438 69.300781 L 36.722656 58.695313 C 36.78125 58.617188 36.824219 58.53125 36.855469 58.441406 L 38.027344 54.988281 L 48.667969 69.207031 C 48.773438 69.347656 48.914063 69.457031 49.074219 69.527344 C 49.957031 70.539063 51.261719 71.199219 52.738281 70.933594 C 54.339844 70.644531 55.601563 69.390625 55.921875 67.804688 C 55.921875 67.804688 55.921875 67.800781 55.921875 67.800781 C 56.109375 66.867188 55.902344 65.984375 55.519531 65.226563 C 55.496094 65.09375 55.449219 64.96875 55.378906 64.859375 L 43.324219 45.851563 L 44.761719 39.472656 L 45.15625 40.035156 C 45.503906 40.535156 46 40.917969 46.574219 41.128906 L 56.765625 44.898438 C 56.824219 44.921875 56.890625 44.9375 56.953125 44.949219 C 57.089844 44.96875 57.269531 45 57.5 45 C 59.421875 45 61 43.421875 61 41.5 C 61 40.257813 60.339844 39.160156 59.359375 38.542969 C 59.304688 38.507813 59.246094 38.480469 59.183594 38.453125 L 50.425781 35.109375 L 46.964844 29.523438 C 47.25 26.628906 44.949219 24 41.957031 24 Z M 37.015625 26 L 41.957031 26 C 43.925781 26 45.347656 27.78125 44.917969 29.699219 L 41.28125 45.816406 C 41.222656 46.074219 41.269531 46.347656 41.410156 46.574219 L 53.167969 65.105469 L 53.972656 64.5625 C 53.519531 64.867188 53.390625 65.472656 53.683594 65.933594 C 53.953125 66.355469 54.074219 66.847656 53.960938 67.410156 C 53.804688 68.171875 53.136719 68.832031 52.382813 68.96875 C 51.488281 69.128906 50.738281 68.726563 50.316406 68.066406 C 50.042969 67.636719 49.484375 67.480469 49.027344 67.707031 L 49.769531 67.339844 L 35.234375 47.917969 C 34.167969 46.492188 33.769531 44.671875 34.144531 42.929688 L 36.617188 31.480469 C 36.707031 31.0625 36.523438 30.632813 36.15625 30.414063 C 35.792969 30.191406 35.324219 30.226563 35 30.5 L 30.097656 34.589844 C 29.917969 34.738281 29.796875 34.945313 29.753906 35.175781 C 29.753906 35.175781 29.316406 37.535156 28.875 39.917969 C 28.433594 42.300781 28 44.636719 27.964844 44.828125 C 27.957031 44.875 27.902344 45.03125 27.902344 45.03125 C 27.894531 45.039063 27.890625 45.050781 27.890625 45.0625 C 27.664063 45.609375 27.136719 46 26.5 46 C 25.671875 46 25.027344 45.359375 25.007813 44.535156 C 25.011719 44.480469 25.023438 44.242188 25.035156 44.15625 C 25.039063 44.15625 25.039063 44.15625 25.035156 44.15625 C 25.027344 44.21875 25.0625 44.019531 25.105469 43.789063 C 25.144531 43.558594 25.203125 43.238281 25.277344 42.84375 C 25.421875 42.0625 25.617188 41.003906 25.832031 39.851563 C 26.257813 37.546875 26.757813 34.867188 27.050781 33.292969 C 27.175781 32.628906 27.511719 32.035156 28.015625 31.59375 L 32.394531 27.742188 C 33.671875 26.617188 35.316406 26 37.015625 26 Z M 46.367188 32.355469 L 48.90625 36.449219 C 49.019531 36.632813 49.191406 36.777344 49.394531 36.855469 L 58.308594 40.261719 C 58.722656 40.53125 59 40.96875 59 41.5 C 59 42.339844 58.339844 43 57.5 43 C 57.472656 43 57.40625 42.988281 57.34375 42.984375 L 47.265625 39.253906 C 47.074219 39.183594 46.910156 39.058594 46.792969 38.890625 L 45.355469 36.839844 Z M 33.125 48.34375 C 33.28125 48.609375 33.445313 48.871094 33.632813 49.117188 L 36.574219 53.046875 L 35.003906 57.664063 L 27.699219 68.0625 C 27.695313 68.066406 27.695313 68.066406 27.695313 68.066406 C 27.671875 68.09375 27.652344 68.117188 27.632813 68.144531 C 27.269531 68.664063 26.683594 69 26 69 C 24.882813 69 24 68.117188 24 67 C 24 66.570313 24.136719 66.183594 24.367188 65.855469 C 24.667969 65.425781 24.589844 64.835938 24.183594 64.503906 L 24.921875 65.058594 L 31.296875 55.984375 C 31.371094 55.875 31.425781 55.757813 31.453125 55.628906 Z M 11 64 C 10.449219 64 10 64.449219 10 65 C 10 65.550781 10.449219 66 11 66 C 11.550781 66 12 65.550781 12 65 C 12 64.449219 11.550781 64 11 64 Z M 15 64 C 14.449219 64 14 64.449219 14 65 C 14 65.550781 14.449219 66 15 66 C 15.550781 66 16 65.550781 16 65 C 16 64.449219 15.550781 64 15 64 Z M 19 64 C 18.449219 64 18 64.449219 18 65 C 18 65.550781 18.449219 66 19 66 C 19.550781 66 20 65.550781 20 65 C 20 64.449219 19.550781 64 19 64 Z M 35 64 C 34.449219 64 34 64.449219 34 65 C 34 65.550781 34.449219 66 35 66 C 35.550781 66 36 65.550781 36 65 C 36 64.449219 35.550781 64 35 64 Z M 39 64 C 38.449219 64 38 64.449219 38 65 C 38 65.550781 38.449219 66 39 66 C 39.550781 66 40 65.550781 40 65 C 40 64.449219 39.550781 64 39 64 Z M 43 64 C 42.449219 64 42 64.449219 42 65 C 42 65.550781 42.449219 66 43 66 C 43.550781 66 44 65.550781 44 65 C 44 64.449219 43.550781 64 43 64 Z M 59 64 C 58.449219 64 58 64.449219 58 65 C 58 65.550781 58.449219 66 59 66 C 59.550781 66 60 65.550781 60 65 C 60 64.449219 59.550781 64 59 64 Z M 63 64 C 62.449219 64 62 64.449219 62 65 C 62 65.550781 62.449219 66 63 66 C 63.550781 66 64 65.550781 64 65 C 64 64.449219 63.550781 64 63 64 Z M 67 64 C 66.449219 64 66 64.449219 66 65 C 66 65.550781 66.449219 66 67 66 C 67.550781 66 68 65.550781 68 65 C 68 64.449219 67.550781 64 67 64 Z';
  var WALK_SVG = '<svg viewBox="0 0 80 80" aria-hidden="true">' +
    '<defs><clipPath id="wclip"><path d="' + WALK_PATH + '"/></clipPath></defs>' +
    '<g clip-path="url(#wclip)">' +
      '<rect class="wf3" x="0" y="0" width="80" height="80"/>' +
      '<rect class="wf2" x="0" y="32" width="80" height="48"/>' +
      '<rect class="wf1" x="0" y="50" width="80" height="30"/>' +
    '</g>' +
    '<path d="' + WALK_PATH + '" fill="none" stroke="#12202c" stroke-width="3.2"/>' +
    '</svg>';
  var MAP_ON = '<i class="on"></i>';
  var MAP_OFF = '<i class="off"></i>';

  var db = null, levels = loadL(), selected = null;
  var flt = { noFirst: false, noLast: false, remont: { none: false, cosm: false, euro: false } };
  var fstate = { new: false, old: false, gone: false };
  var pinned = {};
  var table = document.getElementById('dbtable');
  var host = document.getElementById('cardHost');

  function loadL() {
    try {
      var s = JSON.parse(localStorage.getItem('g31_levels2'));
      if (s && typeof s.dist === 'number') return s;
    } catch (e) {}
    return Object.assign({}, DEFAULTS);
  }
  function saveL() { try { localStorage.setItem('g31_levels2', JSON.stringify(levels)); } catch (e) {} }
  function wOf(k) { return LEVELS[levels[k]].w; }

  function percentile(items, get, higher) {
    var vals = items.map(get).slice().sort(function (a, b) { return a - b; });
    var n = vals.length;
    return function (v) {
      var lo = 0, hi = n;
      while (lo < hi) { var mid = (lo + hi) >> 1; if (vals[mid] < v) lo = mid + 1; else hi = mid; }
      var p = n <= 1 ? 0.5 : lo / (n - 1);
      return higher ? p : 1 - p;
    };
  }
  function ageDays(i) {
    if (!i.first_seen) return 0;
    return Math.max(0, Math.round((Date.now() - Date.parse(i.first_seen)) / 86400000));
  }
  function dropOf(i) {
    var h = i.price_history || [];
    if (h.length < 2) return 0;
    var prev = Math.max.apply(null, h.slice(0, -1).map(function (x) { return x.p; }));
    return h[h.length - 1].p < prev ? prev - h[h.length - 1].p : 0;
  }
  function floorsTotal(i) { return parseInt(i.floors_total, 10) || 0; }
  function floorNum(i) { return parseInt(i.floor, 10) || 0; }
  function num(v, d) { return (Math.round(v * Math.pow(10, d)) / Math.pow(10, d)).toString().replace('.', ','); }
  function fmtDate(s) { if (!s) return ''; var p = s.split('-'); return p[2] + '.' + p[1] + '.' + p[0].slice(2); }

  function ranked(items) {
    var act = items.filter(function (i) { return i.status !== 'gone' && !i.dup; });
    if (!act.length) return [];
    var pDist = percentile(act, function (i) { return i.dist; }, false);
    var pPpm = percentile(act, function (i) { return i.ppm; }, false);
    var pArea = percentile(act, function (i) { return i.area; }, true);
    var sum = (wOf('dist') + wOf('ppm') + wOf('area')) || 1;
    act.forEach(function (i) {
      i._score = 100 * (wOf('dist') * pDist(i.dist) + wOf('ppm') * pPpm(i.ppm) + wOf('area') * pArea(i.area)) / sum;
    });
    act.sort(function (a, b) { return b._score - a._score; });
    act.forEach(function (i, k) { i._rank = k + 1; });
    return act;
  }

  function passes(i) {
    if (flt.noFirst && floorNum(i) === 1) return false;
    if (flt.noLast && floorsTotal(i) && floorNum(i) === floorsTotal(i)) return false;
    var rl = i.remont_level;
    var anyR = flt.remont.none || flt.remont.cosm || flt.remont.euro;
    if (anyR) {
      var ok = false;
      if (flt.remont.none && rl === 0) ok = true;
      if (flt.remont.cosm && rl === 1) ok = true;
      if (flt.remont.euro && rl >= 2) ok = true;
      if (!ok) return false;
    }
    return true;
  }

  function badges(i) {
    if (i.status === 'gone') return '<span class="dbadge gone">снято ' + fmtDate(i.gone_at) + '</span>';
    var out = '', age = ageDays(i);
    if (age <= 7) out += '<span class="dbadge new">Новое</span>';
    else if (age > 60) out += '<span class="dbadge old">висит ' + age + ' дн.</span>';
    var d = dropOf(i);
    if (d > 0) out += '<span class="dbadge drop">−' + Math.round(d / 1000) + '</span>';
    return out;
  }

  function medianPpm() {
    if (window.__medPpm) return window.__medPpm;
    var v = db.items.filter(function (i) { return i.status !== 'gone' && !i.dup; }).map(function (i) { return i.ppm; }).sort(function (a, b) { return a - b; });
    window.__medPpm = v[Math.floor(v.length / 2)] || 0;
    return window.__medPpm;
  }

  function prosCons(i) {
    var pros = [], cons = [], m = medianPpm();
    if (i.dist <= 800) pros.push('рядом с пр. Героев, 31');
    else if (i.dist <= 1500) pros.push('в пешей доступности');
    else cons.push('далеко от цели');

    if (i.ppm < m * 0.9) pros.push('метр дешевле среднего');
    else if (i.ppm > m * 1.15) cons.push('метр дороже среднего');

    if (i.area >= 55) pros.push('много места');
    else if (i.area < 42) cons.push('площадь небольшая');

    var f = floorNum(i), ft = floorsTotal(i);
    if (f === 1) cons.push('первый этаж');
    else if (ft && f === ft) cons.push('последний этаж');
    else if (f > 1) pros.push(f + '-й этаж');

    var rl = i.remont_level;
    if (rl >= 2) pros.push('хорошая отделка');
    else if (rl === 0) cons.push('нужен ремонт');

    if (i.year && +i.year >= 2015) pros.push('новый дом');
    else if (i.year && +i.year < 1980) cons.push('старый фонд');

    var d = dropOf(i);
    if (d > 0) pros.push('подешевело на ' + Math.round(d / 1000) + ' тыс.');

    if (!i.photos || !i.photos.length) cons.push('нет фотографий');
    return { pros: pros.slice(0, 4), cons: cons.slice(0, 3) };
  }

  function hl(text, cls) {
    return cls ? '<span class="hl ' + cls + '">' + text + '</span>' : text;
  }

  function cardHtml(i) {
    var title = (i.rooms ? i.rooms + '-комната, ' : 'Студия, ') + num(i.area, 1) + ' м²';
    var photos = (i.photos || []).slice(0, 6);
    var pc = prosCons(i);
    var rank = parseInt(i._rank, 10) || 999;
    var boxCls = '';

    var _m = medianPpm();
    var aCls = i.area >= 55 ? 'g' : (i.area < 42 ? 'y' : '');
    var pCls = i.ppm < _m * 0.9 ? 'g' : (i.ppm > _m * 1.15 ? 'y' : '');
    var dCls = i.dist <= 800 ? 'g' : (i.dist > 2000 ? 'y' : '');
    var areaTxt = hl(num(i.area, 1) + ' м²', aCls);
    var h = '<article class="card">';
    if (photos.length) {
      h += '<div class="cthumbs">';
      photos.forEach(function (p, k) {
        h += '<img src="' + p + '" data-k="' + k + '" class="' + (k === 0 ? 'on' : '') + '">';
      });
      h += '</div>';
    }
    h += '<div class="body">' +
      '<div class="headrow"><div class="headtext">' +
      '<h3>' + title.replace(num(i.area, 1) + ' м²', areaTxt) + '</h3>' +
      '<p class="addr">' + i.addr + '</p>' +
      '<div class="price">' + num(i.price / 1e6, 2) + ' млн ₽ <span class="ppm">' + hl(Math.round(i.ppm / 1000) + ' тыс. ₽/м²', pCls) + '</span></div>' +
      '<p class="meta">' + (i.floor ? i.floor + ' этаж · ' : '') + hl(i.walk + ' мин пешком', dCls) + ' · ' + hl(i.dist + ' м', dCls) +
      (i.floors_total ? ' · ' + i.floors_total + ' этажей в доме' : '') + '</p>' +
      '</div>' +
      '<div class="chead-right"><a class="go" href="' + (i.url || '#') + '" target="_blank" rel="noopener">ЦИАН→</a>' +
      '<div class="scorebox' + boxCls + '"><span class="sbl">Оценка</span><span class="sbv">' + num(i._score || 0, 1) + '</span></div>' +
      '</div></div>' +
      (typeof i.remont_level === 'number'
        ? '<div class="tags"><span class="tag">' + ['Без ремонта', 'Косметический ремонт', 'Евроремонт', 'Дизайнерский ремонт'][i.remont_level] + '</span></div>'
        : '') +
      (pc.pros.length ? '<p class="why"><b>Плюсы:</b> ' + pc.pros.join(', ') + '.</p>' : '') +
      (pc.cons.length ? '<p class="why"><b>Минусы:</b> ' + pc.cons.join(', ') + '.</p>' : '') +
      '</div></article>';
    return h;
  }

  var pvList = [], pvIdx = 0;

  function openPhoto(list, idx) {
    var v = document.getElementById('pview');
    var im = document.getElementById('pviewImg');
    if (!v || !im) return;
    pvList = list || [];
    pvIdx = idx || 0;
    im.src = pvList[pvIdx] || '';
    v.classList.add('on');
    try { history.pushState({ pv: 1 }, ''); } catch (e) {}
  }

  function closePhoto() {
    var v = document.getElementById('pview');
    if (v) v.classList.remove('on');
  }

  function shiftPhoto(d) {
    if (!pvList.length) return;
    pvIdx = (pvIdx + d + pvList.length) % pvList.length;
    var im = document.getElementById('pviewImg');
    if (im) im.src = pvList[pvIdx];
  }

  function syncPins() {
    var want = {};
    Object.keys(pinned).forEach(function (id) { want[id] = true; });
    if (selected != null) want[String(selected)] = true;

    Array.prototype.forEach.call(document.querySelectorAll('.m.pin'), function (p) {
      var id = p.getAttribute('data-id');
      if (!want[id]) { p.parentNode.removeChild(p); return; }
      p.classList.toggle('sel', id === String(selected));
    });

    Object.keys(want).forEach(function (id) {
      if (document.querySelector('.m.pin[data-id="' + id + '"]')) return;
      var it = db.items.filter(function (x) { return String(x.id) === id; })[0];
      if (!it) return;
      if (window.__addPin) {
        window.__addPin(id, it._rank, it.lat, it.lon, onPinClick);
      }
      var el = document.querySelector('.m.pin[data-id="' + id + '"]');
      if (el) el.classList.toggle('sel', id === String(selected));
    });

    if (window.__refitPins) window.__refitPins();
    tiltPins();
  }

  function tiltPins() {
    var wrap = document.getElementById("markers");
    if (!wrap) return;
    var w = wrap.clientWidth || 1, h = wrap.clientHeight || 1;
    var pins = Array.prototype.slice.call(wrap.querySelectorAll(".m.pin"));
    var pts = pins.map(function (p) {
      return { p: p, x: parseFloat(p.style.left) / 100 * w, y: parseFloat(p.style.top) / 100 * h, seen: false };
    });
    pts.forEach(function (a) { a.near = []; });
    var i, j;
    for (i = 0; i < pts.length; i++) {
      for (j = i + 1; j < pts.length; j++) {
        if (Math.abs(pts[i].x - pts[j].x) < 12 && Math.abs(pts[i].y - pts[j].y) < 22) {
          pts[i].near.push(j);
          pts[j].near.push(i);
        }
      }
    }
    for (i = 0; i < pts.length; i++) {
      if (pts[i].seen) continue;
      var stack = [i], cluster = [];
      pts[i].seen = true;
      while (stack.length) {
        var cur = stack.pop();
        cluster.push(pts[cur]);
        for (j = 0; j < pts[cur].near.length; j++) {
          var n = pts[cur].near[j];
          if (!pts[n].seen) { pts[n].seen = true; stack.push(n); }
        }
      }
      cluster.sort(function (a, b) { return a.x - b.x; });
      var n = cluster.length;
      for (j = 0; j < n; j++) {
        var o = cluster[j];
        var step = n > 1 ? 20 / (n - 1) : 0;
        var tilt = n > 1 ? (j - (n - 1) / 2) * step : 0;
        o.p.style.setProperty("--tilt", tilt + "deg");
        var _isSel = String(o.p.getAttribute("data-id")) === String(selected);
        o.p.style.zIndex = _isSel ? "9" : String(2 + j);
        o.p.__cluster = cluster.map(function (z) { return z.p; });
      }
      if (n === 1) cluster[0].p.__cluster = [cluster[0].p];
    }
  }

  function onPinClick(id) {
    var pin = document.querySelector('.m.pin[data-id="' + id + '"]');
    var cluster = (pin && pin.__cluster) ? pin.__cluster : (pin ? [pin] : []);
    if (!cluster.length) return;
    var idx = -1, k;
    for (k = 0; k < cluster.length; k++) {
      if (String(cluster[k].getAttribute("data-id")) === String(selected)) { idx = k; break; }
    }
    var next = idx >= 0 ? cluster[(idx + 1) % cluster.length] : cluster[cluster.length - 1];
    var it = db.items.filter(function (x) { return String(x.id) === next.getAttribute("data-id"); })[0];
    if (it) select(it);
  }

  function photosBlock(i) {
    var ph = (i.photos || []).slice(0, 10);
    if (!ph.length) return "";
    var h = '<div class="phblock"><div class="cthumbs">';
    ph.forEach(function (p, k) {
      h += '<img src="' + p + '" data-k="' + k + '" class="' + (k === 0 ? "on" : "") + '">';
    });
    return h + "</div></div>";
  }

  function descBlock(i) {
    var pc = prosCons(i);
    var _m = medianPpm();
    var pCls = i.ppm < _m * 0.9 ? "g" : (i.ppm > _m * 1.15 ? "y" : "");
    var dCls = i.dist <= 800 ? "g" : (i.dist > 2000 ? "y" : "");
    var repair = typeof i.remont_level === "number"
      ? ["Без ремонта", "Косметический ремонт", "Евроремонт", "Дизайнерский ремонт"][i.remont_level]
      : "";
    var ph = (i.photos || []).slice(0, 10);
    var h = '<div class="dblock">';
    if (ph.length) {
      h += '<div class="cthumbs dthumbs">' + ph.map(function (p, k) {
        return '<img src="' + p + '" data-k="' + k + '" class="' + (k === 0 ? "on" : "") + '">';
      }).join("") + "</div>";
    }
    h += '<div class="dhead">' +
        '<div class="dprice">' + num(i.price / 1e6, 2) + ' млн ₽ <span class="ppm">' +
          hl(Math.round(i.ppm / 1000) + " тыс. ₽/м²", pCls) + "</span></div>" +
      '</div>' +
      '<p class="meta">' + (i.floor ? (i.floors_total ? i.floor + " этаж из " + i.floors_total + " · " : i.floor + " этаж · ") : "") +
        hl(i.walk + " мин пешком", dCls) + " · " + hl(i.dist + " м", dCls) + "</p>" +
      (repair ? '<span class="tag">' + repair + "</span>" : "") +
      '<div class="dtext">' +
        (pc.pros.length ? '<p class="why"><b>Плюсы:</b> ' + pc.pros.join(", ") + ".</p>" : "") +
        (pc.cons.length ? '<p class="why"><b>Минусы:</b> ' + pc.cons.join(", ") + ".</p>" : "") +
      "</div>" +
      '<a class="go" href="' + (i.url || "#") + '" target="_blank" rel="noopener">ЦИАН→</a>' +
      "</div>";
    return h;
  }

  function select(i, noScroll) {
    if (!i) return;
    var idS = String(i.id);
    var before = table.querySelector('.trow[data-id="' + idS + '"]');
    var top0 = before ? before.getBoundingClientRect().top : null;
    selected = i.id;
    render();
    if (top0 !== null) {
      var after = table.querySelector('.trow[data-id="' + idS + '"]');
      if (after) {
        var dy = after.getBoundingClientRect().top - top0;
        if (Math.abs(dy) > 1) window.scrollBy(0, dy);
      }
    }
    syncPins();
  }

  function buildRows(list) {
    var _any = Object.keys(pinned).length > 0;
    var _hmap = '<svg viewBox="0 0 18 16" width="18" height="16" aria-hidden="true"><path d="M2 3.2 6.5 1.6l5 1.7L16 1.7v10.9l-4.5 1.6-5-1.7L2 14.1z" fill="none" stroke="#12202c" stroke-width="1.3" stroke-linejoin="round"/><path d="M6.5 1.6v10.6M11.5 3.3v10.6" fill="none" stroke="#12202c" stroke-width="1.2"/></svg>';
    if (_any) _hmap = '<svg viewBox="0 0 18 16" width="18" height="16" aria-hidden="true"><path d="M2 3.2 6.5 1.6l5 1.7L16 1.7v10.9l-4.5 1.6-5-1.7L2 14.1z" fill="#b6dfa0" stroke="#12202c" stroke-width="1.3" stroke-linejoin="round"/><path d="M6.5 1.6v10.6M11.5 3.3v10.6" fill="none" stroke="#12202c" stroke-width="1.2"/></svg>';
    var head = '<div class="thead">' +
      '<span class="cnum"><button id="hmapBtn" class="hmap' + (_any ? ' on' : '') + '">' + _hmap + '</button></span><span class="caddr"></span>' +
      '<span class="cwalk walkh"><button id="walkBtn" class="walkbtn l' + levels.dist + '" aria-label="важность близости">' + WALK_SVG + '</button></span>' +
      '<span class="cm2">м²</span><span class="cmln">млн</span><span class="cppm">/м²</span></div>';
    var html = head + '<div class="tbody">';
    list.forEach(function (i, k) {
      var rank = parseInt(i._rank, 10) || 999;
      var cls = 'trow' + (selected === i.id ? ' sel' : '');
      var isPinned = !!pinned[String(i.id)];
      var sc = '';
      var _mm = medianPpm();
      var aCls = i.area >= 55 ? 'g' : (i.area < 42 ? 'y' : '');
      var pCls = i.ppm < _mm * 0.9 ? 'g' : (i.ppm > _mm * 1.15 ? 'y' : '');
      var wCls = i.walk <= 12 ? 'g' : (i.walk >= 30 ? 'y' : '');
      var parts = [];
      var bd = badges(i);
      if (bd) parts.push(bd);
      parts.push('<b class="tscore' + sc + '">' + num(i._score, 1) + '</b>');
      var headTxt = parts.join(' ');

      html += '<div class="' + cls + '" data-id="' + i.id + '">' +
        '<span class="cnum"><button class="mapbtn' + (isPinned ? ' on' : '') + '" data-pin="' + i.id + '">' +
        (isPinned ? MAP_ON : MAP_OFF) + '<span class="mnum"><b>' + i._rank + '</b></span></button></span>' +
        '<span class="caddr">' + headTxt + ' <span class="tdot">·</span> ' + i.addr + '</span>' +
        '<span class="cwalk">' + hl(String(i.walk), wCls) + '</span>' +
        '<span class="cm2">' + hl(num(i.area, 1), aCls) + '</span>' +
        '<span class="cmln">' + num(i.price / 1e6, 2) + '</span>' +
        '<span class="cppm">' + hl(String(Math.round(i.ppm / 1000)), pCls) + '</span></div>';
      if (selected === i.id) html += descBlock(i);
    });
    return html + '</div>';
  }

  function togglePin(id) {
    var it = db.items.filter(function (x) { return String(x.id) === String(id); })[0];
    if (!it) return;
    if (pinned[String(id)]) {
      delete pinned[String(id)];
    } else {
      pinned[String(id)] = true;
    }
    syncPins();
    render();
  }

  function render() {
    var act = ranked(db.items), list;
    if (fstate.gone) {
      list = db.items.filter(function (i) { return i.status === 'gone'; });
      list.sort(function (a, b) { return (b.gone_at || '').localeCompare(a.gone_at || ''); });
      list.forEach(function (i) { i._rank = '—'; i._score = 0; });
    } else {
      list = act;
      if (fstate.new || fstate.old) {
        list = list.filter(function (i) {
          var a = ageDays(i);
          return (fstate.new && a <= 7) || (fstate.old && a > 60);
        });
      }
    }
    list = list.filter(passes);
    if (!selected && list.length) selected = list[0].id;
    table.innerHTML = buildRows(list);

    var active = db.items.filter(function (i) { return i.status !== 'gone' && !i.dup; }).length;
    var tEl = document.getElementById('dbtitle');
    var stamp = tEl ? (tEl.getAttribute('data-stamp') || '') : '';
    document.title = active + ' кв. на ' + stamp + ' МСК';

    Array.prototype.forEach.call(table.querySelectorAll('.trow'), function (tr) {
      tr.addEventListener('click', function (e) {
        if (e.target.closest('.mapbtn')) return;
        var id = tr.getAttribute('data-id');
        var it = db.items.filter(function (x) { return String(x.id) === id; })[0];
        if (it) select(it);
      });
    });
    Array.prototype.forEach.call(table.querySelectorAll('.cthumbs img'), function (t) {
      t.addEventListener('click', function () {
        var all = Array.prototype.map.call(t.parentNode.querySelectorAll('img'), function (x) { return x.getAttribute('src'); });
        openPhoto(all, parseInt(t.getAttribute('data-k'), 10) || 0);
      });
    });

    Array.prototype.forEach.call(table.querySelectorAll('.mapbtn'), function (b) {
      b.addEventListener('click', function (e) {
        e.stopPropagation();
        togglePin(b.getAttribute('data-pin'));
      });
    });

    var wb = document.getElementById('walkBtn');
    if (wb) wb.addEventListener('click', function () {
      levels.dist = (levels.dist + 1) % 4;
      saveL();
      buildControls();
      render();
    });

    var hb = document.getElementById('hmapBtn');
    if (hb) hb.addEventListener('click', function () {
      if (Object.keys(pinned).length) {
        pinned = {};
      } else {
        ranked(db.items).slice(0, 5).forEach(function (i) { pinned[String(i.id)] = true; });
      }
      syncPins();
      render();
    });

    Array.prototype.forEach.call(table.querySelectorAll('.trow'), function (tr) {
      tr.classList.toggle('sel', tr.getAttribute('data-id') === String(selected));
    });
  }

  function segHtml(kind, key, items, current) {
    var h = '<div class="seg">';
    items.forEach(function (it) {
      var on = String(it.v) === String(current) ? ' on' : '';
      h += '<button type="button" class="' + on.trim() + '" data-kind="' + kind + '" data-key="' + key + '" data-v="' + it.v + '">' + it.name + '</button>';
    });
    return h + '</div>';
  }

  function buildControls() {
    var box = document.getElementById('dbw');
    var html = '';
    CRITS.forEach(function (c) {
      html += '<div class="dbline"><div class="dbname">' + c.name + '</div>' + segHtml('w', c.k, LEVELS, levels[c.k]) + '</div>';
    });
    html += '<div class="dbline"><div class="dbname">Этаж</div><div class="toggles">' +
      '<button type="button" class="tgl' + (flt.noFirst ? ' on' : '') + '" data-t="noFirst">Не первый</button>' +
      '<button type="button" class="tgl' + (flt.noLast ? ' on' : '') + '" data-t="noLast">Не последний</button></div></div>';
    var rcount = (flt.remont.none ? 1 : 0) + (flt.remont.cosm ? 1 : 0) + (flt.remont.euro ? 1 : 0);
    html += '<div class="dbline"><div class="dbname">Ремонт</div><div class="toggles">' +
      '<button type="button" class="tgl' + (flt.remont.none ? ' on' : '') + '" data-r="none">Без ремонта</button>' +
      '<button type="button" class="tgl' + (flt.remont.cosm ? ' on' : '') + '" data-r="cosm">Косметический</button>' +
      '<button type="button" class="tgl' + (flt.remont.euro ? ' on' : '') + '" data-r="euro">Евро+</button></div></div>';
    box.innerHTML = html;

    var rst = box.querySelector('#dbrst');
    if (rst) rst.addEventListener('click', function () {
      levels = Object.assign({}, DEFAULTS);
      flt = { noFirst: false, noLast: false, remont: { none: false, cosm: false, euro: false } };
      saveL();
      buildControls();
      render();
    });
    Array.prototype.forEach.call(box.querySelectorAll('.seg button'), function (b) {
      b.addEventListener('click', function () {
        var seg = b.parentNode;
        Array.prototype.forEach.call(seg.querySelectorAll('button'), function (x) { x.classList.remove('on'); });
        b.classList.add('on');
        levels[b.getAttribute('data-key')] = +b.getAttribute('data-v');
        saveL();
        render();
      });
    });
    Array.prototype.forEach.call(box.querySelectorAll('.tgl[data-t]'), function (b) {
      b.addEventListener('click', function () {
        var t = b.getAttribute('data-t');
        flt[t] = !flt[t];
        b.classList.toggle('on', flt[t]);
        render();
      });
    });
    Array.prototype.forEach.call(box.querySelectorAll('.tgl[data-r]'), function (b) {
      b.addEventListener('click', function () {
        var r = b.getAttribute('data-r');
        flt.remont[r] = !flt.remont[r];
        buildControls();
        render();
      });
    });
  }

  Array.prototype.forEach.call(document.querySelectorAll('.dbfilters button'), function (b) {
    b.addEventListener('click', function () {
      var f = b.getAttribute('data-f');
      fstate[f] = !fstate[f];
      b.classList.toggle('on', fstate[f]);
      render();
    });
  });

  var pv = document.getElementById('pview');
  if (pv) {
    pv.addEventListener('click', function (e) { if (e.target.id !== 'pviewImg') closePhoto(); });
    var px0 = 0, py0 = 0;
    pv.addEventListener('touchstart', function (e) { px0 = e.touches[0].clientX; py0 = e.touches[0].clientY; }, { passive: true });
    pv.addEventListener('touchend', function (e) {
      var dx = e.changedTouches[0].clientX - px0, dy = e.changedTouches[0].clientY - py0;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) shiftPhoto(dx < 0 ? 1 : -1);
    }, { passive: true });
    window.addEventListener('popstate', function () {
      if (pv.classList.contains('on')) closePhoto();
    });
    document.addEventListener('keydown', function (e) {
      if (!pv.classList.contains('on')) return;
      if (e.key === 'ArrowRight') shiftPhoto(1);
      if (e.key === 'ArrowLeft') shiftPhoto(-1);
      if (e.key === 'Escape') closePhoto();
    });
  }

  var setBtn = document.getElementById('openSet');
  var drawer = document.getElementById('setDrawer');
  if (setBtn && drawer) setBtn.addEventListener('click', function () { drawer.classList.add('on'); });
  var closeSet = document.getElementById('closeSet');
  if (closeSet && drawer) closeSet.addEventListener('click', function () { drawer.classList.remove('on'); });
  if (drawer) drawer.addEventListener('click', function (e) { if (e.target === drawer) drawer.classList.remove('on'); });

  var dBtn = document.getElementById('dback');
  if (dBtn) dBtn.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: 'smooth' }); });
  var sBtn = document.getElementById('dshare');
  if (sBtn) sBtn.addEventListener('click', function () {
    var data = { title: document.title, url: location.href };
    if (navigator.share) { navigator.share(data).catch(function () {}); }
    else if (navigator.clipboard) { navigator.clipboard.writeText(location.href); }
  });

  var el = document.getElementById('g31db');
  if (el) {
    try { db = JSON.parse(el.textContent); } catch (e) { db = null; }
  }
  function autoPinTop() {
    var act = ranked(db.items).slice(0, 5);
    act.forEach(function (i) { pinned[String(i.id)] = true; });
    syncPins();
    render();
  }

  if (db) { buildControls(); render(); setTimeout(autoPinTop, 300); }
})();

