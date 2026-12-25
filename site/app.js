/* صفحة تصفح بيانات الكتاب. هذا الملف واحد في المستودعات الثلاثة، والمختلف في config.js */
(() => {
'use strict';
const C = window.BOOK;
const SURAHS = 'الفاتحة،البقرة،آل عمران،النساء،المائدة،الأنعام،الأعراف،الأنفال،التوبة،يونس،هود،يوسف،الرعد،إبراهيم،الحجر،النحل،الإسراء،الكهف،مريم،طه،الأنبياء،الحج،المؤمنون،النور،الفرقان،الشعراء،النمل،القصص،العنكبوت،الروم،لقمان،السجدة،الأحزاب،سبأ،فاطر،يس،الصافات،ص،الزمر،غافر،فصلت،الشورى،الزخرف،الدخان،الجاثية،الأحقاف،محمد،الفتح،الحجرات،ق،الذاريات،الطور،النجم،القمر،الرحمن،الواقعة،الحديد،المجادلة،الحشر،الممتحنة،الصف،الجمعة،المنافقون،التغابن،الطلاق،التحريم،الملك،القلم،الحاقة،المعارج،نوح،الجن،المزمل،المدثر،القيامة،الإنسان،المرسلات،النبأ،النازعات،عبس،التكوير،الانفطار،المطففين،الانشقاق،البروج،الطارق،الأعلى،الغاشية،الفجر،البلد،الشمس،الليل،الضحى،الشرح،التين،العلق،القدر،البينة،الزلزلة،العاديات،القارعة،التكاثر،العصر،الهمزة،الفيل،قريش،الماعون،الكوثر،الكافرون،النصر،المسد،الإخلاص،الفلق،الناس'.split('،');
const $ = id => document.getElementById(id);
const el = (tag, cls, ...kids) => { const n = document.createElement(tag); if (cls) n.className = cls; n.append(...kids.filter(k => k != null)); return n; };
const pad = n => String(n).padStart(3, '0');
const arDigits = n => String(n).replace(/\d/g, d => '٠١٢٣٤٥٦٧٨٩'[d]);
const site = new URL('.', location.href).href;

/* ---------- البيانات ---------- */
const cache = new Map();
function load(path) {
  if (!cache.has(path)) {
    const p = fetch(path).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
    p.catch(() => cache.delete(path));
    cache.set(path, p);
  }
  return cache.get(path);
}
const loadAll = () => load(C.file).then(d => d.records);
const surahPath = s => C.surahDir + pad(s) + '.json';
const loadSurah = s => C.surahDir
  ? load(surahPath(s)).then(d => d.records)
  : loadAll().then(rs => rs.filter(r => r.ayahs.some(a => a.surah_number === s)));

/* ---------- البحث: مطابقة بلا تشكيل، ومع خريطة للمواضع الأصلية ---------- */
const DROP = /[\u0610-\u061a\u0640\u064b-\u065f\u06d6-\u06ed\u08d3-\u08ff]/;
const SAME = { 'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ٱ': 'ا', 'ى': 'ي', 'ة': 'ه', 'ؤ': 'و', 'ئ': 'ي' };
function norm(s, dagger) {
  let out = ''; const map = [];
  for (let i = 0; i < s.length; i++) {
    let c = s[i];
    if (c === '\u0670') { if (!dagger) continue; c = 'ا'; }
    else if (DROP.test(c)) continue;
    else if (/\s/.test(c)) c = ' ';
    out += SAME[c] || c.toLowerCase(); map.push(i);
  }
  return { out, map };
}
const fieldsOf = r => [...r.reflections, ...r.word_meanings.map(w => (w.word ? w.word + ': ' : '') + w.meaning), ...r.ayahs.map(a => a.text)];
let index;
async function search(q) {
  const words = norm(q, false).out.split(' ').filter(Boolean);
  const rs = await loadAll();
  index ||= rs.map(r => { const t = fieldsOf(r).join('\n'); return norm(t, false).out + '\n' + norm(t, true).out; });
  return { words, found: rs.filter((_, i) => words.every(w => index[i].includes(w))) };
}
function snippet(r, words) {
  const box = el('span');
  let best = null;
  for (const t of fieldsOf(r)) for (const dg of [false, true]) {
    const n = norm(t, dg), hits = words.map(w => [n.out.indexOf(w), w]).filter(h => h[0] >= 0);
    if (!best || hits.length > best.hits.length) best = { t, n, hits };
  }
  const { t, n, hits } = best;
  const at = n.map[Math.min(...hits.map(h => h[0]))] || 0;
  let from = at > 45 ? t.lastIndexOf(' ', at - 35) + 1 : 0;
  let to = from + 150 < t.length ? t.lastIndexOf(' ', from + 150) : t.length;
  if (to <= at) to = Math.min(t.length, at + 80);
  if (from) box.append('… ');
  const spans = hits.map(([p, w]) => [n.map[p], n.map[p + w.length] ?? t.length]).sort((a, b) => a[0] - b[0]);
  let pos = from;
  for (const [a, b] of spans) {
    if (a < pos || a >= to) continue;
    let e = b; while (e > a && /\s/.test(t[e - 1])) e--;
    box.append(t.slice(pos, a), el('mark', '', t.slice(a, e))); pos = e;
  }
  box.append(t.slice(pos, Math.max(pos, to)));
  if (to < t.length) box.append(' …');
  return box;
}

/* ---------- العرض ---------- */
function refTitle(r, long) {
  if (!r.ayahs.length) return 'بلا آية';
  const g = [];
  for (const a of r.ayahs) {
    const last = g[g.length - 1];
    if (last && last.s === a.surah_number && a.ayah_number === last.to + 1) last.to++;
    else g.push({ s: a.surah_number, from: a.ayah_number, to: a.ayah_number });
  }
  return g.map(x => long
    ? `سورة ${SURAHS[x.s - 1]}، ${x.to > x.from ? `الآيات ${x.from} إلى ${x.to}` : `الآية ${x.from}`}`
    : `${SURAHS[x.s - 1]} ${x.from}${x.to > x.from ? ' إلى ' + x.to : ''}`).join(long ? '؛ ' : '، ');
}
function quoted(text) {
  const p = el('p');
  text.split(/(﴿[^﴾]*﴾)/).forEach(s => p.append(s[0] === '﴿' ? el('span', 'q', s) : s));
  return p;
}
function plain(r) {
  const out = [];
  if (r.ayahs.length) out.push(r.ayahs.map(a => `﴿${a.text}﴾`).join('\n') + `\n[${refTitle(r)}]`);
  if (r.word_meanings.length) out.push('معاني الكلمات:\n' + r.word_meanings.map(w => (w.word ? w.word + ': ' : '') + w.meaning).join('\n'));
  out.push(r.reflections.join('\n\n'));
  out.push(`${C.title}${r.pages.length ? '، ص ' + r.pages.join('–') : ''}`);
  return out.join('\n\n');
}
const linkOf = r => site + '#' + (C.byRecord || !r.ayahs.length ? 'r' + r.id : r.ayahs[0].ayah_key);
function button(label, fn, cls) { const b = el('button', cls, label); b.type = 'button'; b.onclick = fn; return b; }
async function copy(text, done) {
  try { await navigator.clipboard.writeText(text); }
  catch {
    const back = document.activeElement, t = el('textarea', 'sr'); t.value = text; document.body.append(t); t.select();
    const ok = document.execCommand('copy'); t.remove(); back?.focus();
    if (!ok) return toast('تعذر النسخ من هذا المتصفح');
  }
  toast(done);
}
let toastTimer;
function toast(m) { const t = $('toast'); t.textContent = m; t.classList.add('show'); clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.classList.remove('show'); t.textContent = ''; }, 2600); }

function card(r, current) {
  const h = el('h2', '', (C.byRecord ? `الرسالة ${r.id}: ` : '') + refTitle(r, true));
  h.tabIndex = -1;
  const partial = r.ayahs.some(a => !a.is_complete);
  const box = el('article', 'rec panel',
    el('header', '', h, el('p', 'meta', partial ? el('span', 'tag', 'جزء من الآية') : null, partial ? ' ' : '', r.pages.length ? 'صفحة الكتاب ' + r.pages.join('، ') : '')));
  if (r.ayahs.length) {
    const len = r.ayahs.reduce((n, a) => n + a.text.length, 0);
    const v = el('p', 'ayah' + (len > 330 ? ' long' : ''));
    r.ayahs.forEach(a => {
      const mark = el('span', '', '\u00a0' + arDigits(a.ayah_number)); mark.setAttribute('aria-hidden', 'true');
      v.append(el('span', r.ayahs.length > 1 && a.ayah_key === current ? 'on' : '', a.text, mark), ' ');
    });
    box.append(v);
  }
  if (r.word_meanings.length) {
    const dl = el('dl', 'words');
    r.word_meanings.forEach(w => dl.append(el('div', '', el('dt', '', w.word || 'معنى الآية'), el('dd', '', w.meaning))));
    box.append(el('section', 'part', el('h3', '', 'معاني الكلمات'), dl));
  }
  if (r.reflections.length) {
    const solo = r.reflections.length === 1, ol = el(solo ? 'div' : 'ol', 'refl');
    if (solo) { const p = quoted(r.reflections[0]); p.style.font = '400 1.25rem/2.05 var(--read)'; ol.append(p); }
    else { ol.setAttribute('role', 'list'); r.reflections.forEach(t => ol.append(el('li', '', quoted(t)))); }
    box.append(el('section', 'part', el('h3', '', C.unitTitle, solo ? '' : el('small', '', ` (${r.reflections.length})`)), ol));
  }
  const json = JSON.stringify(r, null, 2);
  const pre = el('pre', '', json); pre.tabIndex = 0; pre.setAttribute('role', 'region'); pre.setAttribute('aria-label', 'السجل بصيغة JSON');
  box.append(el('div', 'part acts',
    button('نسخ النص', () => copy(plain(r), 'نُسخ النص')),
    button('نسخ JSON', () => copy(json, 'نُسخ سجل JSON')),
    button('نسخ الرابط', () => copy(linkOf(r), 'نُسخ الرابط'))));
  box.append(el('details', 'part json', el('summary', '', 'السجل كما هو في ملف JSON'), pre));
  return box;
}

/* ---------- الاختيار والتنقل ---------- */
const st = { mode: C.byRecord ? 'record' : 'ayah', surah: 1, ayah: 1, id: 1 };
let ayahMap;   // رقم السورة ← أرقام آياتها الموجودة في الكتاب
async function buildMap() {
  ayahMap = new Map();
  if (C.surahDir) C.ayahCounts.forEach((n, i) => ayahMap.set(i + 1, Array.from({ length: n }, (_, k) => k + 1)));
  else {
    const m = new Map();
    (await loadAll()).forEach(r => r.ayahs.forEach(a => { if (!m.has(a.surah_number)) m.set(a.surah_number, new Set()); m.get(a.surah_number).add(a.ayah_number); }));
    [...m.keys()].sort((a, b) => a - b).forEach(k => ayahMap.set(k, [...m.get(k)].sort((a, b) => a - b)));
  }
  $('surah').replaceChildren(...[...ayahMap.keys()].map(s => new Option(`${s}. ${SURAHS[s - 1]}`, s)));
  if (C.byRecord) $('record').replaceChildren(...(await loadAll()).map(r => new Option(`${r.id}. ${refTitle(r)}`, r.id)));
}
function fillAyahs() {
  if ($('ayah').dataset.surah !== String(st.surah)) {
    $('ayah').replaceChildren(...ayahMap.get(st.surah).map(a => new Option(a, a)));
    $('ayah').dataset.surah = st.surah;
  }
  $('surah').value = st.surah; $('ayah').value = st.ayah;
}
let turn = 0;
async function show(focus) {
  const mine = ++turn, view = $('view');
  const byRec = st.mode === 'record';
  if (C.byRecord) {
    document.querySelectorAll('[name=mode]').forEach(i => { i.checked = i.value === st.mode; });
    $('by-ayah').hidden = byRec; $('by-record').hidden = !byRec; $('record').value = st.id;
  }
  fillAyahs();
  const slow = setTimeout(() => { if (mine === turn) { view.setAttribute('aria-busy', 'true'); $('status').textContent = 'جارٍ التحميل'; } }, 250);
  try {
    const key = `${st.surah}:${st.ayah}`;
    const recs = byRec ? (await loadAll()).filter(r => r.id === st.id) : (await loadSurah(st.surah)).filter(r => r.ayahs.some(a => a.ayah_key === key));
    if (mine !== turn) return;
    view.replaceChildren(...recs.map(r => card(r, byRec ? null : key)));
    const n = recs.reduce((s, r) => s + r.reflections.length, 0);
    const name = byRec ? `الرسالة ${st.id}، ${refTitle(recs[0])}` : `سورة ${SURAHS[st.surah - 1]}، الآية ${st.ayah}`;
    $('status').textContent = byRec ? name : `${name}. ${C.unitTitle}: ${n}`;
    document.title = `${name} | ${C.title}`;
    const hash = '#' + (byRec ? 'r' + st.id : key);
    if (location.hash !== hash) history.replaceState(null, '', hash);
    sample(key, byRec);
    ends();
    if (focus) { const h = view.querySelector('h2'); h.focus({ preventScroll: true }); h.closest('article').scrollIntoView({ block: 'start' }); }
  } catch (e) {
    if (mine !== turn) return;
    $('status').textContent = 'تعذر تحميل البيانات';
    view.replaceChildren(el('div', 'panel msg', el('p', '', 'تعذر تحميل البيانات. تحقق من الاتصال ثم أعد المحاولة.'), button('إعادة المحاولة', () => show(true), 'primary')));
  } finally { clearTimeout(slow); if (mine === turn) view.removeAttribute('aria-busy'); }
}
function neighbour(d) {
  if (st.mode === 'record') { const id = st.id + d; return id >= 1 && id <= $('record').length ? { id } : null; }
  const list = ayahMap.get(st.surah), i = list.indexOf(st.ayah) + d;
  if (list[i]) return { ayah: list[i] };
  const keys = [...ayahMap.keys()], s = keys[keys.indexOf(st.surah) + d];
  return s ? { surah: s, ayah: ayahMap.get(s).at(d > 0 ? 0 : -1) } : null;
}
function ends() { $('prev').disabled = !neighbour(-1); $('next').disabled = !neighbour(1); }
function go(d) { const n = neighbour(d); if (n) { Object.assign(st, n); show(); } }
function lucky() {
  const any = a => a[Math.floor(Math.random() * a.length)];
  if (st.mode === 'record') st.id = 1 + Math.floor(Math.random() * $('record').length);
  else { const all = [...ayahMap].flatMap(([s, l]) => l.map(a => [s, a])); [st.surah, st.ayah] = any(all); }
  show();
}
function readHash() {
  const h = decodeURIComponent(location.hash.slice(1)), a = h.match(/^(\d+):(\d+)$/), r = h.match(/^r(\d+)$/);
  if (a && ayahMap.get(+a[1])?.includes(+a[2])) { st.mode = 'ayah'; st.surah = +a[1]; st.ayah = +a[2]; return true; }
  if (r && C.byRecord && +r[1] >= 1 && +r[1] <= $('record').length) { st.mode = 'record'; st.id = +r[1]; return true; }
  return false;
}

/* ---------- مثال الاستخدام يتبع الاختيار ---------- */
function sample(key, byRec) {
  const url = site + (C.surahDir ? surahPath(st.surah) : C.file);
  const pick = byRec
    ? `const record = records.find(r => r.id === ${st.id});\n\nconsole.log(record.reflections[0]);`
    : `const found = records.filter(r =>\n  r.ayahs.some(a => a.ayah_key === "${key}")\n);\n\nfound.forEach(r => console.log(r.reflections));`;
  $('sample').textContent = `const url = "${url}";\nconst { records } = await fetch(url).then(r => r.json());\n\n${pick}`;
}

/* ---------- نتائج البحث ---------- */
const STEP = 30;
let ask = 0;
async function runSearch(e) {
  e.preventDefault();
  const q = $('q').value.trim(), info = $('found'), list = $('hits'), mine = ++ask;
  list.replaceChildren(); $('more').hidden = true;
  if (norm(q, false).out.replace(/\s/g, '').length < 2) { info.textContent = 'اكتب حرفين على الأقل.'; return; }
  info.textContent = 'جارٍ البحث في الكتاب كله…';
  try {
    const { words, found } = await search(q);
    if (mine !== ask) return;
    info.textContent = found.length ? `عدد السجلات المطابقة: ${found.length}` : 'لا نتائج. جرّب كلمة أقصر أو مرادفاً لها.';
    let shown = 0;
    const add = focus => {
      const items = found.slice(shown, shown + STEP).map(r => {
        const a = el('a', '', el('b', '', (C.byRecord ? r.id + '. ' : '') + refTitle(r)), snippet(r, words));
        a.href = '#' + linkOf(r).split('#')[1];
        a.onclick = ev => { if (ev.ctrlKey || ev.metaKey || ev.shiftKey) return; ev.preventDefault(); history.pushState(null, '', a.href); readHash(); show(true); };
        return el('li', '', a);
      });
      list.append(...items); shown += items.length; $('more').hidden = shown >= found.length;
      if (focus) items[0]?.firstChild.focus();
    };
    $('more').onclick = () => add(true); add();
  } catch { if (mine === ask) info.textContent = 'تعذر تحميل الكتاب للبحث. أعد المحاولة.'; }
}

/* ---------- البداية ---------- */
function theme(t) {
  document.documentElement.dataset.theme = t;
  $('theme').textContent = t === 'dark' ? 'الوضع الفاتح' : 'الوضع الداكن';
}
async function start() {
  try { await buildMap(); }
  catch {
    $('view').replaceChildren(el('div', 'panel msg', el('p', '', 'تعذر تحميل البيانات. تحقق من الاتصال ثم أعد المحاولة.'), button('إعادة المحاولة', start, 'primary')));
    return;
  }
  const linked = readHash();
  if (!linked) Object.assign(st, C.start);
  if (!ayahMap.get(st.surah)?.includes(st.ayah)) { st.surah = [...ayahMap.keys()][0]; st.ayah = ayahMap.get(st.surah)[0]; }
  $('pick').disabled = false;
  show();
}
theme(document.documentElement.dataset.theme);
$('theme').onclick = () => { const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'; theme(t); try { localStorage.setItem('theme', t); } catch {} };
$('surah').onchange = e => { st.surah = +e.target.value; st.ayah = ayahMap.get(st.surah)[0]; show(); };
$('ayah').onchange = e => { st.ayah = +e.target.value; show(); };
if (C.byRecord) {
  $('record').onchange = e => { st.id = +e.target.value; show(); };
  document.querySelectorAll('[name=mode]').forEach(i => { i.onchange = () => { st.mode = i.value; show(); }; });
}
$('prev').onclick = () => go(-1); $('next').onclick = () => go(1); $('random').onclick = lucky;
$('search').onsubmit = runSearch;
$('copy-sample').onclick = () => copy($('sample').textContent, 'نُسخ المثال');
addEventListener('hashchange', () => { if (ayahMap && readHash()) show(true); });
addEventListener('popstate', () => { if (ayahMap && readHash()) show(); });
start();
})();
