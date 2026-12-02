(function () {
  var CRITS = [
    { k: 'ppm', name: '₽/метр' },
    { k: 'dist', name: 'Близость' },
    { k: 'owner', name: 'Собственник' }
  ];
  var LEVELS = [
    { v: 0, name: 'Не важно', w: 0 },
    { v: 1, name: 'Существенно', w: 0.34 },
    { v: 2, name: 'Важно', w: 0.67 },
    { v: 3, name: 'Очень важно', w: 1 }
  ];
  var DEFAULTS = { dist: 3, ppm: 1, area: 1, owner: 2 };
  var WALK_SVG = (window.ICONS && window.ICONS.walker) || '';
  function walkIcon() {
    var k = 'walker-' + (levels.dist + 1);
    return (window.ICONS && (window.ICONS[k] || window.ICONS.walker)) || '';
  }

  function areaIcon() {
    var k = 'slider-' + (levels.area + 1);
    return (window.ICONS && (window.ICONS[k] || window.ICONS['slider-1'])) || '';
  }

  function fractionIcon() {
    var k = 'slider-' + (levels.ppm + 1);
    return (window.ICONS && (window.ICONS[k] || window.ICONS['slider-1'])) || '';
  }

  function priceIcon() {
    return (window.ICONS && window.ICONS.price) || '₽';
  }

  var MAP_ON = '<i class="on"></i>';
  var MAP_OFF = '<i class="off"></i>';

  var db = null, levels = loadL(), selected = null, suppressAutoSelect = false;
  var flt = { noFirst: true, noLast: true, remont: { none: false, cosm: false, euro: false },
              year: { old: false, mid: false, fresh: true },
              mat: { panel: false, brick: false, mono: false } };
  var fstate = { new: false, old: false, owner: false };
  var srcFilter = { avito: false, cian: false, domclick: false, '2gis': false };
  var pinned = {};
  var priceCap = 12;
  var AREA_MIN = 20, AREA_MAX = 100, AREA_STEP = 10;
  var areaMin = 40;
  var shown = 60;
  try { var _pc = parseInt(localStorage.getItem('g31_pricecap'), 10); if (_pc >= 5 && _pc <= 15) priceCap = _pc; } catch (e) {}
  var pinLevels = [0, 10, 20, 9999];
  var pinLevel = 9999;
  var table = document.getElementById('dbtable');
  var host = document.getElementById('cardHost');

  function loadL() {
    try {
      var s = JSON.parse(localStorage.getItem('g31_levels2'));
      if (s && typeof s.dist === 'number') {
        var cl = function (v) { v = +v || 0; return v > 3 ? 3 : (v < 0 ? 0 : v); };
        return { dist: cl(s.dist), ppm: cl(s.ppm), area: cl(s.area), owner: cl(s.owner) };
      }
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
    var sum = (wOf('dist') + wOf('ppm') + wOf('area') + wOf('owner')) || 1;
    var pArea = percentile(act, function (i) { return i.area; }, true);
    act.forEach(function (i) {
      i._score = 100 * (wOf('dist') * pDist(i.dist) + wOf('ppm') * pPpm(i.ppm) + wOf('area') * pArea(i.area) + wOf('owner') * (i.owner ? 1 : 0)) / sum;
    });
    act.sort(function (a, b) { return b._score - a._score; });
    act.forEach(function (i, k) { i._rank = k + 1; });
    return act;
  }

  function passes(i) {
    if (flt.noFirst && floorNum(i) === 1) return false;
    if (flt.noLast && floorsTotal(i) && floorNum(i) === floorsTotal(i)) return false;
    var y = parseInt(i.year, 10) || 0;
    var anyY = flt.year.old || flt.year.mid || flt.year.fresh;
    if (anyY) {
      var okY = (flt.year.old && y && y < 2000) ||
                (flt.year.mid && y >= 2000 && y <= 2011) ||
                (flt.year.fresh && y > 2011);
      if (!okY) return false;
    }
    var mt = (i.material || '').toLowerCase();
    var anyM = flt.mat.panel || flt.mat.brick || flt.mat.mono;
    if (anyM) {
      var okM = (flt.mat.panel && mt.indexOf('панел') === 0) ||
                (flt.mat.brick && mt.indexOf('кирп') === 0) ||
                (flt.mat.mono && mt.indexOf('монол') === 0);
      if (!okM) return false;
    }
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
    if (i.owner) out += '<span class="dbadge ownflag">Собственник</span>';
    if (i.src === 'avito') out += '<span class="dbadge own">Авито</span>';
    else if (i.src === 'manual') out += '<span class="dbadge own">вручную</span>';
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
      '<div class="chead-right">' + srcLinks(i) +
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

  function sourcesOf(i) {
    var out = [{ src: i.src || '2gis', url: i.url || '' }];
    var a1 = (i.addr || '').toLowerCase().replace(/\s+/g, '');
    db.items.forEach(function (x) {
      if (x === i || !x.url) return;
      var sameDup = x.dup && String(x.dup) === String(i.id);
      var a2 = (x.addr || '').toLowerCase().replace(/\s+/g, '');
      var sameFlat = a1 && a2 === a1 && Math.abs((x.area || 0) - (i.area || 0)) < 0.3;
      if (sameDup || sameFlat) out.push({ src: x.src || '2gis', url: x.url });
    });
    var seen = {};
    return out.filter(function (s) {
      var k = (s.src || '') + '|' + (s.url || '');
      if (seen[k]) return false;
      seen[k] = 1;
      return true;
    });
  }

  var SRC_NAMES = { '2gis': '2ГИС', cian: 'ЦИАН', domclick: 'Домклик', avito: 'Авито', manual: 'Вручную' };

  function srcLinks(i) {
    var out = '', seen = {};
    sourcesOf(i).forEach(function (s) {
      var key = s.src || '2gis';
      if (seen[key]) return;
      seen[key] = 1;
      out += '<a class="go" href="' + (s.url || '#') + '" target="_blank" rel="noopener">' +
        (SRC_NAMES[key] || key) + ' →</a>';
    });
    return out;
  }

  function currentList() {
    var list = ranked(db.items);
    if (fstate.owner) {
      list = list.filter(function (i) { return !!i.owner; });
    }
    list = list.filter(function (i) { return (i.price || 0) <= priceCap * 1e6; });
    if (areaMin) list = list.filter(function (i) { return (i.area || 0) >= areaMin; });
    var anySrc = Object.keys(srcFilter).some(function (k) { return srcFilter[k]; });
    if (anySrc) {
      list = list.filter(function (i) {
        return sourcesOf(i).some(function (s) { return srcFilter[s.src]; });
      });
    }
    if (fstate.new || fstate.old) {
      list = list.filter(function (i) {
        var a = ageDays(i);
        return (fstate.new && a <= 7) || (fstate.old && a > 60);
      });
    }
    return list.filter(passes);
  }

  function setTopPins() {
    pinned = {};
    var list = currentList().filter(function (i) { return i.lat && i.lon; });
    var n = pinLevel >= 9999 ? list.length : pinLevel;
    list.slice(0, n).forEach(function (i) { pinned[String(i.id)] = true; });
  }
  function areaLabel() {
    return 'от ' + areaMin + ' м²';
  }

  function openAreaMenu(btn) {
    var old = document.querySelector('.pcmenu');
    if (old) { old.remove(); if (old.__for === btn) return; }
    var menu = document.createElement('div');
    menu.className = 'pcmenu amenu';
    menu.__for = btn;

    var wrap = document.createElement('div');
    wrap.className = 'vwrap';
    var track = document.createElement('div');
    track.className = 'vtrack';
    var knob = document.createElement('div');
    knob.className = 'vknob';
    var labels = document.createElement('div');
    labels.className = 'vlabels';

    wrap.appendChild(track);
    wrap.appendChild(knob);
    for (var v = AREA_MAX; v >= AREA_MIN; v -= AREA_STEP) {
      var sp = document.createElement('span');
      sp.textContent = String(v);
      sp.style.top = ((AREA_MAX - v) / (AREA_MAX - AREA_MIN) * 100) + '%';
      wrap.appendChild(sp);
    }
    menu.appendChild(wrap);

    var tmr = null, drag = false;

    function paint(v) {
      knob.style.top = ((AREA_MAX - v) / (AREA_MAX - AREA_MIN) * 100) + '%';
    }

    function fromY(y) {
      var r = wrap.getBoundingClientRect();
      var p = (y - r.top) / (r.height || 1);
      p = Math.max(0, Math.min(1, p));
      var v = AREA_MAX - p * (AREA_MAX - AREA_MIN);
      v = Math.round(v / AREA_STEP) * AREA_STEP;
      return Math.max(AREA_MIN, Math.min(AREA_MAX, v));
    }

    function apply(y) {
      var v = fromY(y);
      if (v === areaMin) return;
      areaMin = v;
      paint(v);
      try { localStorage.setItem('g31_areamin', String(v)); } catch (e) {}
      if (tmr) clearTimeout(tmr);
      tmr = setTimeout(function () { render(); }, 110);
    }

    wrap.addEventListener('pointerdown', function (ev) {
      ev.preventDefault();
      drag = true;
      try { wrap.setPointerCapture(ev.pointerId); } catch (e) {}
      apply(ev.clientY);
    });
    wrap.addEventListener('pointermove', function (ev) { if (drag) apply(ev.clientY); });
    wrap.addEventListener('pointerup', function () {
      if (!drag) return;
      drag = false;
      selected = null;
      suppressAutoSelect = true;
      repinTop();
    });
    wrap.addEventListener('pointercancel', function () { drag = false; });

    paint(areaMin);

    document.body.appendChild(menu);
    var r = btn.getBoundingClientRect();
    menu.style.top = Math.round(r.bottom - 1) + 'px';
    menu.style.left = Math.max(8, Math.round(r.left)) + 'px';
    setTimeout(function () {
      document.addEventListener('click', function close(ev) {
        if (!menu.contains(ev.target)) { menu.remove(); document.removeEventListener('click', close); }
      });
    }, 0);
  }

  function openPriceMenu(btn) {
    var old = document.querySelector('.pcmenu');
    if (old) { old.remove(); if (old.__for === btn) return; }
    var menu = document.createElement('div');
    menu.className = 'pcmenu';
    menu.__for = btn;
    for (var v = 5; v <= 15; v++) {
      (function (val) {
        var b = document.createElement('button');
        b.textContent = val + ' млн ₽';
        if (val === priceCap) b.className = 'on';
        b.addEventListener('click', function (ev) {
          ev.stopPropagation();
          priceCap = val;
          try { localStorage.setItem('g31_pricecap', String(val)); } catch (e) {}
          menu.remove();
          repinTop();
        });
        menu.appendChild(b);
      })(v);
    }
    document.body.appendChild(menu);
    var r = btn.getBoundingClientRect();
    menu.style.top = Math.round(r.bottom + 6) + 'px';
    menu.style.left = Math.max(8, Math.round(r.left - 40)) + 'px';
    setTimeout(function () {
      document.addEventListener('click', function close(ev) {
        if (!menu.contains(ev.target)) { menu.remove(); document.removeEventListener('click', close); }
      });
    }, 0);
  }

  function repinTop() {
    shown = 60;
    selected = null;
    suppressAutoSelect = true;
    setTopPins();
    render();
    syncPins();
  }

  function updatePinNumbers() {
    var byId = {};
    db.items.forEach(function (x) { byId[String(x.id)] = x; });
    Array.prototype.forEach.call(document.querySelectorAll('.m.pin'), function (p) {
      var id = p.getAttribute('data-id');
      var it = byId[id];
      var b = p.querySelector('.pnum') || p.querySelector('.mnum b');
      if (it && b && it._rank != null) b.textContent = it._rank;
    });
  }

  function hmapHtml() {
    var ic = (window.ICONS && window.ICONS.minimap) || '';
    if (!ic) return '';
    var _pi = pinLevels.indexOf(pinLevel);
    if (_pi < 0) _pi = 3;
    var n = _pi;
    var panels = [
      'M5 7.5 11 9.5 11 24.5 5 22.5Z',
      'M13 9.5 19 7.5 19 22.5 13 24.5Z',
      'M21 7.5 27 9.5 27 24.5 21 22.5Z'
    ];
    var fill = '';
    for (var i = 0; i < n; i++) fill += '<path d="' + panels[i] + '" fill="#B6DFA0"/>';
    return ic.replace(/<svg([^>]*)>/, '<svg$1>' + fill);
  }

  function spreadPins() {
    var wrap = document.getElementById('markers');
    if (!wrap) return;
    var box = wrap.getBoundingClientRect();
    if (!box.height && wrap.parentElement) box = wrap.parentElement.getBoundingClientRect();
    var w = Math.round(box.width) || 0, h = Math.round(box.height) || 0;
    if (w < 50 || h < 50) return;
    var pins = Array.prototype.slice.call(wrap.querySelectorAll('.m.pin'));
    var groups = {};
    pins.forEach(function (p) {
      if (p.dataset.bx === undefined) {
        p.dataset.bx = p.style.left;
        p.dataset.by = p.style.top;
      }
      var key = p.dataset.bx + '|' + p.dataset.by;
      (groups[key] = groups[key] || []).push(p);
    });
    Object.keys(groups).forEach(function (k) {
      var arr = groups[k];
      var bx = parseFloat(k.split('|')[0]) || 0;
      var by = parseFloat(k.split('|')[1]) || 0;
      if (arr.length < 2) {
        arr[0].style.left = bx + '%';
        arr[0].style.top = by + '%';
        arr[0].style.zIndex = '';
        return;
      }
      var r = Math.min(26, 10 + arr.length * 3);
      arr.forEach(function (p, i) {
        var ang = (2 * Math.PI * i) / arr.length - Math.PI / 2;
        p.style.left = (bx + (Math.cos(ang) * r) / w * 100) + '%';
        p.style.top = (by + (Math.sin(ang) * r) / h * 100) + '%';
        p.style.zIndex = String(10 + i);
      });
    });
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
    spreadPins();
    updatePinNumbers();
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
        o.p.style.setProperty("--tilt", "0deg");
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
      (i.year || i.material ? (i.year ? i.year + " год" : "") + (i.year && i.material ? " · " : "") + (i.material || "") + " · " : "") +
        hl(i.walk + " мин пешком", dCls) + " · " + hl(i.dist + " м", dCls) + "</p>" +
      (i.owner ? '<span class="tag ownertag">Собственник</span> ' : "") +
      (repair ? '<span class="tag">' + repair + "</span>" : "") +
      '<div class="dtext">' +
        (pc.pros.length ? '<p class="why"><b>Плюсы:</b> ' + pc.pros.join(", ") + ".</p>" : "") +
        (pc.cons.length ? '<p class="why"><b>Минусы:</b> ' + pc.cons.join(", ") + ".</p>" : "") +
      "</div>" +
      srcLinks(i) +
      "</div>";
    return h;
  }

  function select(i, noScroll) {
    if (!i) return;
    var idS = String(i.id);
    var before = table.querySelector('.trow[data-id="' + idS + '"]');
    var top0 = before ? before.getBoundingClientRect().top : null;
    var prev = selected != null ? table.querySelector('.trow[data-id="' + selected + '"]') : null;
    var below = false;
    if (prev && before && prev !== before) {
      below = !!(prev.compareDocumentPosition(before) & 4);
    }
    selected = i.id;
    render();
    if (below) { syncPins(); return; }
    if (top0 !== null) {
      var after = table.querySelector('.trow[data-id="' + idS + '"]');
      if (after) {
        var dy = after.getBoundingClientRect().top - top0;
        if (Math.abs(dy) > 1) window.scrollBy(0, dy);
      }
    }
    syncPins();
  }

  function buildHead() {
    var _any = Object.keys(pinned).length > 0;
    var _hmap = hmapHtml();
    var _lvlcls = (_any ? ' on' : '');
    return '<div class="thead">' +
      '<span class="cnum"><button id="hmapBtn" class="hmap' + _lvlcls + '">' + _hmap + '</button></span><span class="caddr"></span>' +
      '<span class="cmln ccur"></span>' +
      '<span class="cm2"><div class="hdrop">' +
      '<button id="priceBtn" class="pcapbtn">до ' + priceCap + ' млн ₽ <span class="pchev">▾</span></button>' +
      '<button id="areaBtn" class="pcapbtn abtn">' + areaLabel() + ' <span class="pchev">▾</span></button>' +
      '</div></span>' +
      '<span class="cppm"><div class="hppm"><button id="ppmBtn" class="areabtn" aria-label="важность цены за метр">' + fractionIcon() + '</button><span class="hlabel">₽/м²</span></div></span>' +
      '<span class="cwalk walkh"><button id="walkBtn" class="walkbtn" aria-label="важность близости">' + walkIcon() + '</button></span></div>';
  }

  function buildRows(list) {
    var html = '<div class="tbody">';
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
        '<span class="mnum"><b>' + i._rank + '</b></span></button></span>' +
        '<span class="caddr">' + headTxt + ' <span class="tdot">·</span> ' + i.addr + '</span>' +
        '<span class="cmln">' + num(i.price / 1e6, 2) + '</span>' +
        '<span class="cm2">' + hl(num(i.area, 1), aCls) + '</span>' +
        '<span class="cppm">' + hl(String(Math.round(i.ppm / 1000)), pCls) + '</span>' +
        '<span class="cwalk">' + hl(String(i.walk), wCls) + '</span></div>';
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
    var list = currentList();
    list.forEach(function (it, k) { it._rank = k + 1; });
    if (!selected && list.length && !suppressAutoSelect) selected = list[0].id;
    suppressAutoSelect = false;
    var _headEl = document.getElementById('dbtablehead');
    if (_headEl) _headEl.innerHTML = buildHead();
    var _rows = list.slice(0, shown);
    var _more = list.length > shown ? '<div class="morewrap"><button id="moreBtn">Показать ещё ' + Math.min(60, list.length - shown) + '</button></div>' : '';
    if (!list.length) _more = '<div class="morewrap" style="color:#7b8894;font:14px \'Segoe UI\',Arial">Под эти условия ничего не подошло — ослабьте фильтры.</div>';
    table.innerHTML = buildRows(_rows) + _more;
    var mb = document.getElementById('moreBtn');
    if (mb) mb.addEventListener('click', function () { shown += 60; render(); });
    updatePinNumbers();

    var active = db.items.filter(function (i) { return i.status !== 'gone' && !i.dup; }).length;
    var tEl = document.getElementById('dbtitle');
    var stamp = tEl ? (tEl.getAttribute('data-stamp') || '') : '';
    document.title = active + ' кв. на ' + stamp + ' МСК';

    Array.prototype.forEach.call(table.querySelectorAll('.trow'), function (tr) {
      tr.addEventListener('click', function (e) {
        if (e.target.closest('.mapbtn')) return;
        var id = tr.getAttribute('data-id');
        var it = db.items.filter(function (x) { return String(x.id) === id; })[0];
        if (!it) return;
        if (String(selected) === String(it.id)) {
          selected = null;
          suppressAutoSelect = true;
          render();
          syncPins();
          return;
        }
        select(it);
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
      levels.dist = (levels.dist + 1) % 3;
      saveL();
      buildControls();
      repinTop();
    });

    var ab = document.getElementById('areaBtn');
    if (ab) ab.addEventListener('click', function (ev) { ev.stopPropagation(); openAreaMenu(ab); });

    var pb = document.getElementById('ppmBtn');
    if (pb) pb.addEventListener('click', function () {
      levels.ppm = (levels.ppm + 1) % 3;
      saveL();
      buildControls();
      repinTop();
    });

    var pb = document.getElementById('priceBtn');
    if (pb) pb.addEventListener('click', function (ev) { ev.stopPropagation(); openPriceMenu(pb); });

    var hb = document.getElementById('hmapBtn');
    if (hb) hb.addEventListener('click', function () {
      var idx = pinLevels.indexOf(pinLevel);
      pinLevel = pinLevels[(idx + 1) % pinLevels.length];
      setTopPins();
      render();
      syncPins();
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
    html += '<div class="dbline"><div class="dbname">Год дома</div><div class="toggles">' +
      '<button type="button" class="tgl' + (flt.year.old ? ' on' : '') + '" data-y="old">до 2000</button>' +
      '<button type="button" class="tgl' + (flt.year.mid ? ' on' : '') + '" data-y="mid">2000–2011</button>' +
      '<button type="button" class="tgl' + (flt.year.fresh ? ' on' : '') + '" data-y="fresh">после 2011</button></div></div>';
    html += '<div class="dbline"><div class="dbname">Дом</div><div class="toggles">' +
      '<button type="button" class="tgl' + (flt.mat.panel ? ' on' : '') + '" data-m="panel">Панельный</button>' +
      '<button type="button" class="tgl' + (flt.mat.brick ? ' on' : '') + '" data-m="brick">Кирпичный</button>' +
      '<button type="button" class="tgl' + (flt.mat.mono ? ' on' : '') + '" data-m="mono">Монолитный</button></div></div>';
    box.innerHTML = html;

    var rst = box.querySelector('#dbrst');
    if (rst) rst.addEventListener('click', function () {
      levels = Object.assign({}, DEFAULTS);
      flt = { noFirst: true, noLast: true, remont: { none: false, cosm: false, euro: false },
              year: { old: false, mid: false, fresh: true },
              mat: { panel: false, brick: false, mono: false } };
      saveL();
      buildControls();
      repinTop();
    });
    Array.prototype.forEach.call(box.querySelectorAll('.seg button'), function (b) {
      b.addEventListener('click', function () {
        var seg = b.parentNode;
        Array.prototype.forEach.call(seg.querySelectorAll('button'), function (x) { x.classList.remove('on'); });
        b.classList.add('on');
        levels[b.getAttribute('data-key')] = +b.getAttribute('data-v');
        saveL();
        repinTop();
      });
    });
    Array.prototype.forEach.call(box.querySelectorAll('.tgl[data-t]'), function (b) {
      b.addEventListener('click', function () {
        var t = b.getAttribute('data-t');
        flt[t] = !flt[t];
        b.classList.toggle('on', flt[t]);
        selected = null;
        suppressAutoSelect = true;
        setTopPins();
        render();
        syncPins();
      });
    });
    Array.prototype.forEach.call(box.querySelectorAll('.tgl[data-r]'), function (b) {
      b.addEventListener('click', function () {
        var r = b.getAttribute('data-r');
        flt.remont[r] = !flt.remont[r];
        buildControls();
        repinTop();
      });
    });
    Array.prototype.forEach.call(box.querySelectorAll('.tgl[data-y]'), function (b) {
      b.addEventListener('click', function () {
        var k = b.getAttribute('data-y');
        flt.year[k] = !flt.year[k];
        b.classList.toggle('on', flt.year[k]);
        buildControls();
        repinTop();
      });
    });
    Array.prototype.forEach.call(box.querySelectorAll('.tgl[data-m]'), function (b) {
      b.addEventListener('click', function () {
        var k = b.getAttribute('data-m');
        flt.mat[k] = !flt.mat[k];
        b.classList.toggle('on', flt.mat[k]);
        buildControls();
        repinTop();
      });
    });
  }

  Array.prototype.forEach.call(document.querySelectorAll('.dbfilters button'), function (b) {
    b.addEventListener('click', function () {
      var f = b.getAttribute('data-f') || '';
      if (f.indexOf('src:') === 0) {
        var s = f.slice(4);
        srcFilter[s] = !srcFilter[s];
        b.classList.toggle('on', srcFilter[s]);
      } else {
        fstate[f] = !fstate[f];
        b.classList.toggle('on', fstate[f]);
      }
      selected = null;
      suppressAutoSelect = true;
      setTopPins();
      render();
      syncPins();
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

  if (window.G31DB) db = window.G31DB;
  if (!db) {
    var el = document.getElementById('g31db');
    if (el) {
      try { db = JSON.parse(el.textContent); } catch (e) { db = null; }
    }
  }
  function initMapZoom() {
    var map = document.getElementById('map');
    var layer = document.getElementById('mplayer');
    if (!map || !layer) return;
    var s = 1, tx = 0, ty = 0, dragging = false, moved = false;
    var sx = 0, sy = 0, startTx = 0, startTy = 0;

    function apply() {
      layer.style.transform = 'translate(' + tx + 'px,' + ty + 'px) scale(' + s + ')';
      map.style.setProperty('--mz', s);
    }
    function clampPan() {
      var w = map.clientWidth, h = map.clientHeight;
      var maxX = (s - 1) * w, maxY = (s - 1) * h;
      tx = Math.min(0, Math.max(-maxX, tx));
      ty = Math.min(0, Math.max(-maxY, ty));
    }
    function zoomAt(cx, cy, factor) {
      var ns = Math.min(4, Math.max(1, s * factor));
      if (ns === s) return;
      var k = ns / s;
      tx = cx - k * (cx - tx);
      ty = cy - k * (cy - ty);
      s = ns;
      clampPan();
      apply();
      var hint = document.getElementById('maphint');
      if (hint && s > 1.02) hint.classList.add('hide');
    }

    map.addEventListener('wheel', function (e) {
      if (e.ctrlKey || !e.deltaY) return;
      e.preventDefault();
      var r = map.getBoundingClientRect();
      zoomAt(e.clientX - r.left, e.clientY - r.top, e.deltaY < 0 ? 1.18 : 1 / 1.18);
    }, { passive: false });

    var pts = {}, pinchDist = 0, pinchScale = 1;
    function ptCount() { return Object.keys(pts).length; }
    map.addEventListener('pointerdown', function (e) {
      pts[e.pointerId] = { x: e.clientX, y: e.clientY };
      if (ptCount() === 2) {
        var k = Object.keys(pts);
        var a = pts[k[0]], b = pts[k[1]];
        pinchDist = Math.hypot(a.x - b.x, a.y - b.y) || 1;
        pinchScale = s;
        dragging = false;
        return;
      }
      if (e.target.closest('.m.pin')) return;
      dragging = true; moved = false;
      sx = e.clientX; sy = e.clientY; startTx = tx; startTy = ty;
      map.classList.add('dragging');
      try { map.setPointerCapture(e.pointerId); } catch (err) {}
    });
    map.addEventListener('pointermove', function (e) {
      if (pts[e.pointerId]) { pts[e.pointerId].x = e.clientX; pts[e.pointerId].y = e.clientY; }
      if (ptCount() === 2) {
        var k = Object.keys(pts);
        var a = pts[k[0]], b = pts[k[1]];
        var d = Math.hypot(a.x - b.x, a.y - b.y) || 1;
        var r = map.getBoundingClientRect();
        var mx = (a.x + b.x) / 2 - r.left, my = (a.y + b.y) / 2 - r.top;
        zoomAt(mx, my, (d / pinchDist) * pinchScale / s);
        e.preventDefault();
      }
    });
    map.addEventListener('pointermove', function (e) {
      if (!dragging) return;
      var dx = e.clientX - sx, dy = e.clientY - sy;
      if (Math.abs(dx) + Math.abs(dy) > 3) moved = true;
      tx = startTx + dx; ty = startTy + dy;
      clampPan();
      apply();
    });
    function endDrag(e) {
      delete pts[e.pointerId];
      if (!dragging) return;
      dragging = false;
      map.classList.remove('dragging');
      try { map.releasePointerCapture(e.pointerId); } catch (err) {}
    }
    map.addEventListener('pointerup', endDrag);
    map.addEventListener('pointercancel', endDrag);

    // двойной клик — сброс
    map.addEventListener('dblclick', function (e) {
      if (e.target.closest('.m.pin')) return;
      s = 1; tx = 0; ty = 0; apply();
      var hint = document.getElementById('maphint');
      if (hint) hint.classList.remove('hide');
    });

    apply();
  }

  function startApp() {
    buildControls();
    render();
    initMapZoom();
    setTimeout(autoPinTop, 300);
    setTimeout(spreadPins, 1200);
    setTimeout(loadDetail, 250);
    window.addEventListener('resize', spreadPins);
  }
  var detailLoaded = false;
  function loadDetail() {
    if (detailLoaded || !db) return;
    detailLoaded = true;
    var _base = location.origin + location.pathname.replace(/[^\/]*$/, "");
    fetch(_base + 'scripts/dbdetail.json', { cache: 'default' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (detail) {
        db.items.forEach(function (it) {
          var d = detail[String(it.id)];
          if (d) {
            if (d.photos) it.photos = d.photos;
            if (d.url) it.url = d.url;
          }
        });
        render();
        syncPins();
      })
      .catch(function (e) { detailLoaded = false; console.error('detail load failed', e); });
  }

  function autoPinTop() {
    setTopPins();
    syncPins();
    render();
  }

  if (db) startApp();
})();

