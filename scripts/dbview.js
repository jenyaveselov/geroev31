(function () {







  var ROWCOLS = '56px minmax(0,1fr) 44px 68px 34px';







  var HEADGAP = 4;







  var HEADORDER = ['hmap', 'price', 'area', 'ppm', 'walk'];







  var HEADOFFSETS = {};







  var HEADHEIGHT = 42;







  var CRITS = [







    { k: 'ppm', name: '₽/метр' },







    { k: 'dist', name: 'Близость' }







  ];







  var LEVELS = [







    { v: 0, name: 'Не важно', w: 0 },







    { v: 1, name: '', w: 0.25 },







    { v: 2, name: 'Существенно', w: 0.5 },







    { v: 3, name: '', w: 0.75 },







    { v: 4, name: 'Важно', w: 1 }







  ];







  var DEFAULTS = { dist: 4, ppm: 2, area: 2, owner: 3 };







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















  var db = null, levels = Object.assign({}, DEFAULTS), selected = null, suppressAutoSelect = false;







  var flt = { noFirst: true, noLast: true, remont: { none: false, cosm: false, euro: false },







              year: { old: false, mid: false, fresh: true },







              mat: { panel: false, brick: false, mono: false } };







  var fstate = { new: false, old: false, owner: false };







  var srcFilter = { avito: false, cian: false, domclick: false, '2gis': false };







  var pinned = {};







  var favs = {};







  var promoted = [];







  var favOrderPending = true;







  try { (JSON.parse(localStorage.getItem('g31_favs') || '[]') || []).forEach(function (id) { favs[String(id)] = 1; }); } catch (e) {}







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







        var cl = function (v) { v = +v || 0; return v > 4 ? 4 : (v < 0 ? 0 : v); };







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







    var act = items.filter(function (i) { return (i.status !== 'gone' || favs[String(i.id)]) && !i.dup; });







    if (!act.length) return [];







    var pDist = percentile(act, function (i) { return i.dist; }, false);







    var pPpm = percentile(act, function (i) { return i.ppm; }, false);







    var sum = (wOf('dist') + wOf('ppm') + wOf('area')) || 1;







    var pArea = percentile(act, function (i) { return i.area; }, true);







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







    var y = parseInt(i.year, 10) || 0;







    var anyY = flt.year.old || flt.year.mid || flt.year.fresh;







    if (anyY && y) {







      var okY = (flt.year.old && y < 2000) ||







                (flt.year.mid && y >= 2000 && y <= 2011) ||







                (flt.year.fresh && y > 2011);







      if (!okY) return false;







    }







    var mt = (i.material || '').toLowerCase();







    var anyM = flt.mat.panel || flt.mat.brick || flt.mat.mono;







    if (anyM && mt) {







      var okM = (flt.mat.panel && mt.indexOf('панел') === 0) ||







                (flt.mat.brick && mt.indexOf('кирп') === 0) ||







                (flt.mat.mono && mt.indexOf('монол') === 0);







      if (!okM) return false;







    }







    var rl = i.remont_level;







    var anyR = flt.remont.none || flt.remont.cosm || flt.remont.euro;







    if (anyR && typeof rl === 'number') {







      var ok = false;







      if (flt.remont.none && rl === 0) ok = true;







      if (flt.remont.cosm && rl === 1) ok = true;







      if (flt.remont.euro && rl >= 2) ok = true;







      if (!ok) return false;







    }







    return true;







  }















  function badges(i) {







    if (i.status === 'gone') return '<span class="dbadge gone">Снято с публикации</span>';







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







    var photos = (i.photos || []);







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















  document.addEventListener('click', function (ev) {
    var t = ev.target;
    if (!t || !t.id) return;
    if (t.id === 'pviewClose') { closePhoto(); return; }
    if (t.id === 'pviewPrev' || t.id === 'pviewNext') {
      if (!pvList.length) return;
      pvIdx = (pvIdx + (t.id === 'pviewNext' ? 1 : -1) + pvList.length) % pvList.length;
      var im = document.getElementById('pviewImg');
      if (im) im.src = pvList[pvIdx];
    }
  });

  function ensureGalleryOnTop() {
    var v = document.getElementById('pview');
    if (v && v.parentElement !== document.body) document.body.appendChild(v);
  }

  function openPhoto(list, idx) {
    ensureGalleryOnTop();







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















  function favFirst(list) {







    if (!Object.keys(favs).length) return list;







    var fav = [], rest = [];







    list.forEach(function (i) { (favs[String(i.id)] ? fav : rest).push(i); });







    return fav.concat(rest);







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







    list = list.filter(passes);







    var isTop = function (it) {







      var k = String(it.id);







      return !!favs[k] || promoted.indexOf(k) >= 0;







    };







    var extraTop = db.items.filter(function (i) { return isTop(i) && list.indexOf(i) < 0; });







    var topIn = list.filter(isTop);







    var restIn = list.filter(function (i) { return !isTop(i); });







    return extraTop.concat(topIn).concat(restIn);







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















  function photosBlock(i) {







    var ph = (i.photos || []);







    if (!ph.length) return "";







    var h = '<div class="phblock"><div class="cthumbs">';







    ph.forEach(function (p, k) {







      h += '<img src="' + p + '" data-k="' + k + '" class="' + (k === 0 ? "on" : "") + '">';







    });







    return h + "</div></div>";







  }















  function priceChart(i) {







    var hist = i.price_history || [];







    if (hist.length < 2) return '';







    var pts = hist.map(function (x) { return x.p / 1e6; });







    var min = Math.min.apply(null, pts), max = Math.max.apply(null, pts);







    var span = (max - min) || 0.001;







    var W = 100, H = 28;







    var coords = pts.map(function (v, k) {







      var x = pts.length === 1 ? 0 : (k / (pts.length - 1)) * W;







      var y = H - ((v - min) / span) * (H - 6) - 3;







      return x.toFixed(1) + ',' + y.toFixed(1);







    }).join(' ');







    var first = pts[0], last = pts[pts.length - 1];







    var diff = last - first;







    var cls = diff < 0 ? 'down' : (diff > 0 ? 'up' : 'flat');







    var arrow = diff < 0 ? '↓' : (diff > 0 ? '↑' : '=');







    return '<div class="pchart ' + cls + '">' +







      '<div class="pchead">История цены: ' + num(first, 2) + ' → ' + num(last, 2) + ' млн ' +







      '<b>' + arrow + ' ' + num(Math.abs(diff), 2) + ' млн</b></div>' +







      '<svg viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none">' +







      '<polyline points="' + coords + '" fill="none" stroke="#1f8a4c" stroke-width="2" ' +







      'stroke-linejoin="round" stroke-linecap="round"/></svg>' +







      '<div class="pcax"><span>' + fmtDate(hist[0].d) + '</span><span>' + fmtDate(hist[hist.length - 1].d) + '</span></div>' +







      '</div>';







  }















  function descBlock(i) {







    var pc = prosCons(i);







    var _m = medianPpm();







    var pCls = i.ppm < _m * 0.9 ? "g" : (i.ppm > _m * 1.15 ? "y" : "");







    var dCls = i.dist <= 800 ? "g" : (i.dist > 2000 ? "y" : "");







    var repair = typeof i.remont_level === "number"







      ? ["Без ремонта", "Косметический ремонт", "Евроремонт", "Дизайнерский ремонт"][i.remont_level]







      : "";







    var ph = (i.photos || []);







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







      (i.year || i.material ? (i.year ? i.year + " года" : "") +







        (i.year && i.material ? " · " : "") +







        (i.material ? i.material.charAt(0).toUpperCase() + i.material.slice(1) : "") + " · " : "") +







        hl(i.walk + " мин пешком", dCls) + " · " + hl(i.dist + " м", dCls) + "</p>" +







      (i.owner ? '<span class="tag ownertag">Собственник</span> ' : "") +







      (repair ? '<span class="tag">' + repair + "</span>" : "") +







      (repair ? '' : '') +







      '<div class="dtext">' +







        (pc.pros.length ? '<p class="why"><b>Плюсы:</b> ' + pc.pros.join(", ") + ".</p>" : "") +







        (pc.cons.length ? '<p class="why"><b>Минусы:</b> ' + pc.cons.join(", ") + ".</p>" : "") +







      "</div>" +







      priceChart(i) +







      srcLinks(i) +







      "</div>";







    return h;







  }















  function scrollToSelected(idS) {







    var el = table.querySelector('.trow[data-id="' + idS + '"]');







    if (!el) {







      var lst = currentList();







      var idx = -1;







      for (var q = 0; q < lst.length; q++) if (String(lst[q].id) === String(idS)) { idx = q; break; }







      if (idx >= shown) { shown = idx + 20; render(); el = table.querySelector('.trow[data-id="' + idS + '"]'); }







    }







    if (!el) return;







    var scroller = null, walk = el.parentElement;
    while (walk && walk !== document.body) {
      var st = getComputedStyle(walk);
      if (/(auto|scroll)/.test(st.overflowY) && walk.scrollHeight > walk.clientHeight + 4) { scroller = walk; break; }
      walk = walk.parentElement;
    }
    var headEl = document.getElementById('dbtablehead');
    var headBottom = headEl ? headEl.getBoundingClientRect().bottom : null;

    if (scroller) {
      /* цель: низ шапки таблицы, если она видна; иначе верх панели */
      var boxTop = scroller.getBoundingClientRect().top;
      var target = boxTop;
      var scrollerBottom = scroller.getBoundingClientRect().bottom;
      if (headBottom !== null && headBottom > boxTop && headBottom < scrollerBottom) {
        target = headBottom;
      }
      var lastFav = document.querySelector('.trow.fav.fav-last');
      if (lastFav) {
        var lfBottom = lastFav.getBoundingClientRect().bottom;
        if (lfBottom > target && lfBottom < scrollerBottom - 40) target = lfBottom;
      }
      var d0 = el.getBoundingClientRect().top - target;
      scroller.scrollTo({ top: scroller.scrollTop + d0, behavior: 'auto' });
      requestAnimationFrame(function () {
        var hb = document.getElementById('dbtablehead');
        var scB = scroller.getBoundingClientRect();
        var t2 = scB.top;
        var hbBottom = hb ? hb.getBoundingClientRect().bottom : null;
        if (hbBottom !== null && hbBottom > t2 && hbBottom < scB.bottom) t2 = hbBottom;
        var lf = document.querySelector('.trow.fav.fav-last');
        if (lf) {
          var lb = lf.getBoundingClientRect().bottom;
          if (lb > t2 && lb < scB.bottom - 40) t2 = lb;
        }
        var d1 = el.getBoundingClientRect().top - t2;
        if (Math.abs(d1) > 1) scroller.scrollTo({ top: scroller.scrollTop + d1, behavior: 'auto' });
      });
    } else {
      var head = document.getElementById('dbtablehead');
      var target = head ? head.getBoundingClientRect().bottom : 245;
      var delta = el.getBoundingClientRect().top - target - 2;
      if (Math.abs(delta) > 2) window.scrollBy({ top: delta, behavior: 'smooth' });
    }







  }















  function focusOnItem(i) {







    if (!ymap || !i || !i.lat || !i.lon) return;







    ymap.setCenter([i.lat, i.lon], ymap.getZoom(), { duration: 400 });







  }















  function onPinClick(id) {
    var it = db.items.filter(function (x) { return String(x.id) === String(id); })[0];
    if (!it) return;
    if (String(selected) === String(id)) {
      selected = null;
      suppressAutoSelect = true;
      render();
      syncPins();
      if (document.body.classList.contains('mapfs')) hideSheet();
      return;
    }
    select(it, true);
  }

  function select(i, fromPin) {







    if (!i) return;







    var idS = String(i.id);







    if (fromPin) {







      selected = i.id;







      suppressAutoSelect = true;







      render();







      syncPins();







      if (document.body.classList.contains('mapfs')) showSheet(i);







      else scrollToSelected(idS);







      return;







    }







    var before = table.querySelector('.trow[data-id="' + idS + '"]');







    var top0 = before ? before.getBoundingClientRect().top : null;







    var prev = selected != null ? table.querySelector('.trow[data-id="' + selected + '"]') : null;







    var below = false;







    if (prev && before && prev !== before) {







      below = !!(prev.compareDocumentPosition(before) & 4);







    }







    selected = i.id;







    render();







    focusOnItem(i);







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

    var parts = {

      hmap: '<button id="hmapBtn" class="hmap' + _lvlcls + '">' + _hmap + '</button>',

      price: '<button id="priceBtn" class="pcapbtn">до ' + priceCap + ' млн ₽ ▾</button>',

      area: '<button id="areaBtn" class="pcapbtn">' + areaLabel() + ' ▾</button>',

      ppm: '<button id="ppmBtn" class="areabtn" aria-label="важность цены за метр">' +

        fractionIcon() + '</button><span class="hlabel">₽/м²</span>',

      walk: '<button id="walkBtn" class="walkbtn" aria-label="важность близости">' + walkIcon() + '</button>'

    };

    var order = (typeof HEADORDER !== 'undefined' ? HEADORDER : ['hmap', 'price', 'area', 'ppm', 'walk'])

      .filter(function (k) { return parts[k]; });

    return '<div class="thead">' + order.map(function (k, idx) {

      var off = (typeof HEADOFFSETS !== 'undefined' && (HEADOFFSETS[k] || HEADOFFSETS[idx])) || 0;

      return '<span class="hcell hc-' + k + '"' + (off ? ' style="transform:translateX(' + off + 'px)"' : '') +

        '>' + parts[k] + '</span>';

    }).join('') + '</div>';

  }



  function buildRows(list) {







    var html = '<div class="tbody">';







    list.forEach(function (i, k) {







      var rank = parseInt(i._rank, 10) || 999;







      var cls = 'trow' + (selected === i.id ? ' sel' : '') + (favs[String(i.id)] ? ' fav' : '');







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















      html += '<div class="' + cls + '" data-id="' + i.id + '" style="grid-template-columns:' + ROWCOLS + ';gap:4px">' +







        '<span class="cnum"><button class="favbtn' + (favs[String(i.id)] ? ' on' : '') + '" data-fav="' + i.id + '">' +







        starSvg(!!favs[String(i.id)]) + '<span class="fprice">' + pinLabel(i) + '</span></button></span>' +







        '<span class="caddr">' + headTxt + ' <span class="tdot">·</span> ' + i.addr + '</span>' +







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







    var _fc = document.getElementById('foundcount');







    if (_fc) _fc.textContent = 'Найдено: ' + list.length;







    var _headEl = document.getElementById('dbtablehead');







    if (_headEl) _headEl.innerHTML = buildHead();







    var _rows = list.slice(0, shown);







    var _more = list.length > shown ? '<div class="morewrap"><button id="moreBtn">Показать ещё ' + Math.min(60, list.length - shown) + '</button></div>' : '';







    favOrderPending = false;







    if (!list.length) _more = '<div class="morewrap" style="color:#7b8894;font:14px \'Segoe UI\',Arial">Под эти условия ничего не подошло — ослабьте фильтры.</div>';







    table.innerHTML = buildRows(_rows) + _more;

    /* избранные: закрепляем под шапкой, друг под другом */
    (function () {
      var favRows = table.querySelectorAll('.trow.fav');
      if (!favRows.length) return;
      var headEl2 = document.getElementById('dbtablehead');
      var headH = headEl2 ? headEl2.getBoundingClientRect().height : 44;
      var stickTop = 0;
      if (headEl2) {
        var tp = parseFloat(getComputedStyle(headEl2).top);
        if (!isNaN(tp)) stickTop = tp;
      }
      var acc = stickTop;
      Array.prototype.forEach.call(favRows, function (row, k) {
        row.classList.remove('fav-last');
        row.style.top = Math.round(headH + acc) + 'px';
        acc += row.getBoundingClientRect().height;
        if (k === favRows.length - 1) row.classList.add('fav-last');
      });
    })();







    var mb = document.getElementById('moreBtn');







    if (mb) mb.addEventListener('click', function () { shown += 60; render(); });















    var active = db.items.filter(function (i) { return i.status !== 'gone' && !i.dup; }).length;







    var tEl = document.getElementById('dbtitle');







    var stamp = tEl ? (tEl.getAttribute('data-stamp') || '') : '';







    document.title = active + ' кв. на ' + stamp + ' МСК';















    Array.prototype.forEach.call(table.querySelectorAll('.trow'), function (tr) {







      tr.addEventListener('click', function (e) {







        if (e.target.closest('.mapbtn') || e.target.closest('.favbtn')) return;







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















    Array.prototype.forEach.call(table.querySelectorAll('.favbtn'), function (b) {







      b.addEventListener('click', function (e) {







        e.stopPropagation();







        e.preventDefault();







        toggleFav(b.getAttribute('data-fav'));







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







      levels.dist = (levels.dist + 1) % 5;







      saveL();







      buildControls();







      repinTop();







    });















    var ab = document.getElementById('areaBtn');







    if (ab) ab.addEventListener('click', function (ev) { ev.stopPropagation(); openAreaMenu(ab); });















    var ppmZone = document.querySelector('#dbtablehead .hc-ppm') || document.querySelector('.thead .hc-ppm');







    if (ppmZone) ppmZone.addEventListener('click', function (ev) {







      ev.stopPropagation();







      levels.ppm = (levels.ppm + 1) % 5;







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







    html += '<div class="sblock">' +







      '<div class="slegend"><span>Не важно</span><span></span><span>Существенно</span><span></span><span>Важно</span></div>';







    CRITS.forEach(function (c) {







      html += '<div class="srow"><span class="sname">' + c.name + '</span>' +







        '<input type="range" class="srng" min="0" max="4" step="1" data-k="' + c.k + '" value="' + levels[c.k] +







        '" style="--fill:' + (levels[c.k] / 4 * 100) + '%"></div>';







    });







    html += '</div>';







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







    Array.prototype.forEach.call(box.querySelectorAll('.srng'), function (inp) {







      var tmr = null;







      inp.addEventListener('input', function () {







        levels[inp.getAttribute('data-k')] = parseInt(inp.value, 10) || 0;







        inp.style.setProperty('--fill', (levels[inp.getAttribute('data-k')] / 4 * 100) + '%');







        saveL();







        if (tmr) clearTimeout(tmr);







        tmr = setTimeout(function () { render(); syncPins(); }, 120);







      });







      inp.addEventListener('change', function () {







        levels[inp.getAttribute('data-k')] = parseInt(inp.value, 10) || 0;







        saveL();







        selected = null;







        suppressAutoSelect = true;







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







  var ymap = null, ypins = null, ymarks = {};







  var YCENTER = [59.85897, 30.15329];















  function starSvg(on) {







    return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.6l2.95 5.98 6.6.96-4.78 4.66 1.13 6.58L12 17.7l-5.9 3.08 1.13-6.58L2.45 9.54l6.6-.96z" ' +







      'fill="' + (on ? '#ffd21f' : 'none') + '" stroke="#12202c" stroke-width="0.9" stroke-linejoin="round"/></svg>';







  }















  function toggleFav(id) {







    id = String(id);







    var adding = !favs[id];







    if (adding) { favs[id] = 1; if (promoted.indexOf(id) < 0) promoted.unshift(id); }







    else {







      delete favs[id];







      var pi = promoted.indexOf(id);







      if (pi >= 0) promoted.splice(pi, 1);







    }







    try { localStorage.setItem('g31_favs', JSON.stringify(Object.keys(favs))); } catch (e) {}







    render(); syncPins();
    if (adding) { scrollToSelected(id); }
    return;







    var btn = document.querySelector('.favbtn[data-fav="' + id + '"]');







    if (btn) {







      btn.classList.toggle('on', !!favs[id]);







      var svg = btn.querySelector('svg path');







      if (svg) svg.setAttribute('fill', favs[id] ? '#ffd21f' : 'none');







    }







  }















  function pinLabel(it) {







    if (!it || !it.price) return '';







    return num(it.price / 1e6, 1);







  }















  function pinSvg(n, sel) {







    var fill = sel ? '#ffd21f' : '#b6dfa0';







    var col = '#12202c';







    return '<svg xmlns="http://www.w3.org/2000/svg" width="34" height="44" viewBox="0 0 28 36">' +







      '<path d="M14 1.5c6.9 0 12.5 5.4 12.5 12.1 0 8.6-9.4 17.9-12.5 20.9C10.9 31.5 1.5 22.2 1.5 13.6 1.5 6.9 7.1 1.5 14 1.5z" ' +







      'fill="' + fill + '" stroke="#12202c" stroke-width="1.6"/>' +







      '<text x="14" y="18" text-anchor="middle" dominant-baseline="middle" font-family="Segoe UI,Arial" font-size="10" font-weight="700" fill="' + col + '">' + n + '</text>' +







      '</svg>';







  }















  function pinHref(n, sel) {







    return 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(pinSvg(n, sel));







  }















  function buildMapUi() {







    var map = document.getElementById('map');







    if (!map || document.getElementById('fsBtn')) return;







    var b = document.createElement('button');







    b.id = 'fsBtn';







    b.className = 'fsbtn';







    b.title = 'Развернуть карту';







    b.innerHTML = '&#9974;';







    b.addEventListener('click', toggleMapFs);







    map.appendChild(b);







    document.addEventListener('keydown', function (e) {







      if (e.key === 'Escape' && document.body.classList.contains('mapfs')) toggleMapFs();







    });







  }















  function toggleMapFs() {







    document.body.classList.toggle('mapfs');







    var on = document.body.classList.contains('mapfs');







    var b = document.getElementById('fsBtn');







    if (b) b.innerHTML = on ? '&#10005;' : '&#9974;';







    if (!on) { hideSheet(); }







    if (ymap) setTimeout(function () { ymap.container.fitToViewport(); }, 60);







    if (on && selected != null) {







      var it = db.items.filter(function (x) { return String(x.id) === String(selected); })[0];







      if (it && it.lat && it.lon) {







        setTimeout(function () {







          ymap.setCenter([it.lat, it.lon], ymap.getZoom(), { duration: 200 });







          showSheet(it);







        }, 120);







      }







    }







  }















  function closeSheetAndClear() {







    hideSheet();







    if (selected != null) {







      selected = null;







      suppressAutoSelect = true;







      render();







      syncPins();







    }







  }















  function showSheet(it) {







    var sh = document.getElementById('pinsheet');







    if (!sh) {







      sh = document.createElement('div');







      sh.id = 'pinsheet';







      sh.className = 'pinsheet';







      document.body.appendChild(sh);







    }







    sh.innerHTML = '<div class="psgrab"></div><button class="psx" id="psClose">&times;</button>' + descBlock(it);







    sh.classList.add('on');







    sh.onclick = function (e) { if (e.target === sh) { closeSheetAndClear(); } };







    var cl = document.getElementById('psClose');







    if (cl) cl.addEventListener('click', function (e) { e.stopPropagation(); closeSheetAndClear(); });







    var wrap = sh.querySelector('.dthumbs');







    if (wrap) {







      wrap.addEventListener('click', function (e) {







        var img = e.target.closest('img');







        if (!img) return;







        e.stopPropagation();







        var imgs = wrap.querySelectorAll('img');







        var k = Array.prototype.indexOf.call(imgs, img);







        if (k < imgs.length - 1) {







          imgs[k + 1].scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' });







        } else {







          imgs[0].scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' });







        }







      });







    }







  }















  function hideSheet() {







    var sh = document.getElementById('pinsheet');







    if (sh) sh.classList.remove('on');







  }















  function nearestPinAt(clientX, clientY) {







    if (!ymap) return null;







    var zoom = ymap.getZoom();







    var proj = ymap.options.get('projection');







    var gp = ymap.converter.pageToGlobal([clientX + window.pageXOffset, clientY + window.pageYOffset]);







    var best = null, bestD = 24;







    Object.keys(pinned).forEach(function (id) {







      var it = db.items.filter(function (x) { return String(x.id) === String(id); })[0];







      if (!it || !it.lat || !it.lon) return;







      var g2 = proj.toGlobalPixels([it.lat, it.lon], zoom);







      var d = Math.sqrt(Math.pow(g2[0] - gp[0], 2) + Math.pow(g2[1] - gp[1], 2));







      if (d < bestD) { bestD = d; best = id; }







    });














    return best;







  }















  function initMap() {







    if (!window.ymaps || !document.getElementById('map')) return;







    ymaps.ready(function () {







      var el = document.getElementById('map');







      if (!el || ymap) return;







      ymap = new ymaps.Map(el, {







        center: YCENTER,







        zoom: 13,







        controls: ['zoomControl'],







        suppressMapOpenBlock: true







      });







      ypins = new ymaps.GeoObjectCollection();







      ymap.geoObjects.add(ypins);







      buildMapUi();














      syncPins();







      fitPins();







    });







  }















  function fitPins() {







    if (!ymap) return;







    var pts = [];







    Object.keys(pinned).forEach(function (id) {







      var it = db.items.filter(function (x) { return String(x.id) === String(id); })[0];







      if (it && it.lat && it.lon) pts.push([it.lat, it.lon]);







    });







    if (!pts.length) { ymap.setCenter(YCENTER, 13); return; }







    if (pts.length === 1) { ymap.setCenter(pts[0], 15); return; }







    var lats = pts.map(function (p) { return p[0]; }), lons = pts.map(function (p) { return p[1]; });







    ymap.setBounds([[Math.min.apply(null, lats), Math.min.apply(null, lons)],







                    [Math.max.apply(null, lats), Math.max.apply(null, lons)]], { checkZoomRange: true, zoomMargin: 24 });







  }















  function makePlacemark(it, isSel) {







    var pm = new ymaps.Placemark([it.lat, it.lon], { dbid: String(it.id) }, {







      iconLayout: 'default#image',







      iconImageHref: pinHref(pinLabel(it), isSel),







      iconImageSize: [34, 44],







      iconImageOffset: [-17, -44],







      hasBalloon: false,







      hasHint: false,







      zIndex: isSel ? 900 : 100







    });







    pm.events.add('click', function (e) {
      if (e && e.get) { var de = e.get('domEvent'); if (de) de.stopPropagation(); }
      onPinClick(it.id);
    });
    return pm;







  }















  function syncPins() {







    if (!ymap || !ypins) return;







    var want = {};







    Object.keys(pinned).forEach(function (id) { want[id] = 1; });







    if (selected != null) want[String(selected)] = 1;















    Object.keys(ymarks).forEach(function (id) {







      if (!want[id]) {







        ypins.remove(ymarks[id]);







        delete ymarks[id];







      }







    });















    Object.keys(want).forEach(function (id) {







      var it = db.items.filter(function (x) { return String(x.id) === String(id); })[0];







      if (!it || !it.lat || !it.lon) return;







      var isSel = String(selected) === String(id);







      var cur = ymarks[id];







      if (cur) {







        ypins.remove(cur);







        delete ymarks[id];







      }







      var pm = makePlacemark(it, isSel);







      ymarks[id] = pm;







      ypins.add(pm);







    });







  }















  function startApp() {







    buildControls();







    render();







    initMap();







    setTimeout(autoPinTop, 300);







    setTimeout(loadDetail, 250);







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















