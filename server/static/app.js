'use strict';
/* 新帖存档 · 出发信息屏
   左边是本批帖子（新的在上），右边读首帖全文；数据来自本机存档程序。 */
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const params = new URLSearchParams(location.search);
const DEMO = params.has('demo');            // 截图、预览用：读 preview/topics.json，不连存档程序
const URL_THEME = params.get('theme');
const motionOK = () => !matchMedia('(prefers-reduced-motion: reduce)').matches;
const narrow = () => matchMedia('(max-width: 900px)').matches;
const saved = {
  get: (k, d) => { try { return JSON.parse(localStorage.getItem('lda.' + k)) ?? d; } catch { return d; } },
  set: (k, v) => localStorage.setItem('lda.' + k, JSON.stringify(v)),
};

/* ---------- 接口 ---------- */
let demo = null;
async function demoApi(path, opts) {
  demo ??= await fetch('preview/topics.json').then(r => r.json());
  if (opts.method === 'POST') return { ok: true };
  if (path === '/api/state') {
    return { rev: 1, push: { connected: true, mode: 'login' }, ext: { alive: true, ok: true }, pending: { details: 1, content: 0, media: 0 } };
  }
  if (path === '/api/topics') return params.get('demo') === 'empty' ? { ...demo, topics: [], count: 0 } : demo;
  const id = path.split('/').pop();
  const t = demo.topics.find(x => String(x.id) === id);
  return { ...t, html: demo.contents[id] ?? null, attachments: demo.attachments?.[id] || [], media: demo.media?.[id] || { total: 0, done: 0 } };
}
const api = (path, opts = {}) => (DEMO ? demoApi(path, opts)
  : fetch(path, { ...opts, headers: { 'X-LDA': '1', 'Content-Type': 'application/json' } })
    .then(r => (r.ok ? r.json() : Promise.reject(new Error('HTTP ' + r.status)))));
const post = (path, body) => api(path, { method: 'POST', body: JSON.stringify(body) });

const S = {
  data: null,
  rev: null,
  q: '',
  cats: saved.get('cats', null),   // null = 全部分区；否则是选中的分区 id 列表
  current: null,
  readerSig: null,
  known: new Set(),
  first: true,
  mode: document.documentElement.dataset.mode || 'auto',
};

/* ---------- 日屏、夜屏 ---------- */
const MODES = ['auto', 'day', 'night'];
const MODE_LABEL = { auto: '日夜按时间自动切换', day: '日屏', night: '夜屏' };
function themeFor(mode) {
  if (mode === 'day' || mode === 'night') return mode;
  const h = new Date().getHours();
  return h >= 7 && h < 19 ? 'day' : 'night';
}
function applyTheme(mode, save) {
  S.mode = mode;
  const root = document.documentElement;
  root.dataset.mode = mode;
  const t = themeFor(mode);
  if (root.dataset.theme !== t) { root.dataset.theme = t; repaintFrame(); }
  $('#theme use').setAttribute('href', mode === 'auto' ? '#i-auto' : mode === 'day' ? '#i-sun' : '#i-moon');
  $('#theme').setAttribute('aria-label', MODE_LABEL[mode] + '，点一下切换');
  $('#theme').title = MODE_LABEL[mode];
  if (save) {
    saved.set('theme', mode);
    if (!DEMO) post('/api/ui', { theme: mode }).catch(() => {});
  }
}
$('#theme').addEventListener('click', () => applyTheme(MODES[(MODES.indexOf(S.mode) + 1) % MODES.length], true));
setInterval(() => { if (S.mode === 'auto') applyTheme('auto'); }, 60000);

/* ---------- 状态灯 ---------- */
function renderLights(s) {
  let lights;
  if (!s) {
    lights = [['bad', '存档程序没在运行', '打不开本机的存档程序']];
  } else {
    const p = s.push, e = s.ext, pd = s.pending || {};
    const push = p.connected === null ? ['warn', '推送连接中', '第一次连接推送服务器']
      : !p.connected ? ['bad', '推送断开', p.error || '推送连接出错，正在重连']
        : p.mode === 'login' ? ['ok', '推送 · 登录', '用你的登录身份接收推送'] : ['warn', '推送 · 匿名', '还没拿到登录 key，等级分区的帖子收不到'];
    const n = (pd.details || 0) + (pd.content || 0) + (pd.media || 0);
    const ext = !e.alive ? ['bad', '扩展未连接', 'Chrome 扩展超过两分钟没来，标题、正文和附件暂时补不了']
      : e.ok === false && e.error === 'cf' ? ['warn', '需要打开一次 linux.do', '后台请求被 CF 拦了，打开一次 linux.do 就能继续']
        : e.logged_in === false ? ['warn', '扩展没登录', 'Chrome 里没登录 linux.do']
          : ['ok', n ? `补全 ${n}` : '补全正常', n ? `待补：标题 ${pd.details || 0}，正文 ${pd.content || 0}，图片附件 ${pd.media || 0}` : '标题、正文、图片附件都补齐了'];
    lights = [push, ext];
  }
  const html = lights.map(([c, t, tip]) => `<span class="light ${c}" title="${esc(tip)}"><i></i>${esc(t)}</span>`).join('');
  if ($('#lights').innerHTML !== html) $('#lights').innerHTML = html;
}

/* ---------- 站台（分区） ---------- */
const catOf = id => S.data?.categories?.[id];
const catName = id => (catOf(id)?.name || (id == null ? '未知分区' : `分区 ${id}`)).replace(/, (Lv\d)/, ' $1');
const catColor = id => '#' + (catOf(id)?.color || '8a8a8a');
function setCats(v) {
  S.cats = v;
  saved.set('cats', v);
  render();
}
function renderPlats() {
  const counts = new Map();
  for (const t of S.data.topics) counts.set(String(t.category_id), (counts.get(String(t.category_id)) || 0) + 1);
  const sel = S.cats ? new Set(S.cats) : null;
  const tip = '单击只看这一类；按住 Ctrl 单击可多选';
  const html = `<span class="plat-list"><button type="button" class="plat all" data-all aria-pressed="${!sel}"><span class="t">全部<b>${S.data.topics.length}</b></span></button>`
    + [...counts].sort((a, b) => b[1] - a[1]).map(([id, n]) =>
      `<button type="button" class="plat" data-cat="${esc(id)}" aria-pressed="${!sel || sel.has(id)}" title="${tip}">`
      + `<span class="sq" style="background:${esc(catColor(id))}"></span><span class="t">${esc(catName(id))}<b>${n}</b></span></button>`).join('')
    + '</span><span class="plat-acts"><button type="button" data-act="all">全选</button><button type="button" data-act="none">全不选</button></span>';
  const nav = $('#plats');
  if (nav.innerHTML !== html) nav.innerHTML = html;
  nav.classList.toggle('filtered', !!sel);
}
$('#plats').addEventListener('click', e => {
  const b = e.target.closest('button');
  if (!b) return;
  if (b.dataset.all !== undefined || b.dataset.act === 'all') return setCats(null);
  if (b.dataset.act === 'none') return setCats([]);
  const id = b.dataset.cat;
  if (e.ctrlKey || e.metaKey || e.shiftKey) {
    const all = [...new Set(S.data.topics.map(t => String(t.category_id)))];
    const cur = new Set(S.cats ?? all);
    cur.has(id) ? cur.delete(id) : cur.add(id);
    return setCats(all.every(x => cur.has(x)) ? null : [...cur]);
  }
  setCats(S.cats && S.cats.length === 1 && S.cats[0] === id ? null : [id]);
});

/* ---------- 搜索 ---------- */
// 点开过的帖子只标成已读，留在列表里；清掉旧版「只看未读」记下的开关
localStorage.removeItem('lda.unread');
localStorage.removeItem('lda.hiddenCats');
let qTimer;
$('#q').addEventListener('input', e => {
  clearTimeout(qTimer);
  qTimer = setTimeout(() => { S.q = e.target.value.trim().toLowerCase(); render(); }, 120);
});

function visible(t) {
  if (S.cats && !S.cats.includes(String(t.category_id))) return false;
  if (S.q) {
    const hay = [t.title, t.author, t.author_name, t.excerpt, catName(t.category_id), ...(t.tags || [])].join(' ').toLowerCase();
    if (!hay.includes(S.q)) return false;
  }
  return true;
}

/* ---------- 出发屏 ---------- */
function when(t) { return new Date(t.created_at || t.received_at * 1000); }
function hm(d) { return d.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', hour12: false }); }
function fullTime(t) {
  const d = when(t), now = new Date();
  return (d.toDateString() === now.toDateString() ? '今天 ' : `${d.getMonth() + 1}月${d.getDate()}日 `) + hm(d);
}
function status(t) {
  if (t.state === 'pending') return ['wait', '补全中'];
  if (t.state === 'missing') return ['miss', '没取到'];
  if (t.id === S.current) return ['cur', '正在看'];
  if (t.seen) return ['read', '已读'];
  if (t.content_gone) return ['miss', '仅标题'];
  if (!t.has_content) return ['wait', '补正文'];
  return ['ok', '可读'];
}
function rowInner(t) {
  const time = hm(when(t)).split('').map((c, i) => `<span class="d" style="--i:${i}">${c}</span>`).join('');
  const title = t.title ? esc(t.title) : t.state === 'missing' ? `#${t.id} 没取到标题` : `#${t.id} 等待补全`;
  const meta = [
    `<span class="c"><span class="sq" style="background:${esc(catColor(t.category_id))}"></span>${esc(catName(t.category_id))}</span>`,
    t.author ? `<span>${esc(t.author)}</span>` : '',
    t.images ? `<span>${t.images} 图</span>` : '',
    t.files ? `<span>${t.files} 附件</span>` : '',
    t.reply_count ? `<span>${t.reply_count} 回复</span>` : '',
  ].join('');
  const [sc, st] = status(t);
  return `<time datetime="${esc(t.created_at || '')}">${time}</time><span><h3>${title}</h3><span class="m">${meta}</span></span><span class="st ${sc}">${st}</span>`;
}
const sigOf = t => [t.title, t.state, t.seen, t.category_id, t.author, t.images, t.files, t.reply_count, t.has_content,
  t.content_gone, t.id === S.current, catName(t.category_id), catColor(t.category_id)].join('|');

const rowEls = new Map();
function render() {
  if (!S.data) return;
  renderPlats();
  const list = $('#rows');
  const vis = S.data.topics.filter(visible);
  const keep = new Set();
  let cursor = list.firstElementChild;
  for (const t of vis) {
    keep.add(t.id);
    let r = rowEls.get(t.id);
    const sig = sigOf(t);
    if (!r) {
      const li = document.createElement('li');
      li.innerHTML = `<button type="button" class="row" data-id="${t.id}"></button>`;
      r = { li, btn: li.firstElementChild, sig: null };
      rowEls.set(t.id, r);
      if (!S.first && !S.known.has(t.id)) {
        r.btn.classList.add('arrive');
        setTimeout(() => r.btn.classList.remove('arrive'), 2600);
      }
    }
    if (r.sig !== sig) {
      r.btn.innerHTML = rowInner(t);
      r.btn.classList.toggle('read', !!t.seen && t.id !== S.current);
      r.btn.classList.toggle('ph', !t.title);
      r.btn.setAttribute('aria-current', String(t.id === S.current));
      r.sig = sig;
    }
    if (r.li === cursor) cursor = cursor.nextElementSibling;
    else list.insertBefore(r.li, cursor);
  }
  for (const [id, r] of rowEls) if (!keep.has(id)) { r.li.remove(); rowEls.delete(id); }
  for (const t of S.data.topics) S.known.add(t.id);
  S.first = false;
  $('#blank').textContent = S.data.topics.length ? '选一条帖子来读' : '等新帖进站';
  const empty = $('#empty');
  empty.hidden = vis.length > 0;
  empty.textContent = !S.data.topics.length ? '这一批还没有新帖'
    : S.cats && !S.cats.length ? '一个分区都没选' : '没有符合条件的帖子';
}

$('#rows').addEventListener('click', e => {
  const b = e.target.closest('.row');
  if (b) open(Number(b.dataset.id), true);
});

/* ---------- 阅读区 ---------- */
function topicUrl(t) { return `https://linux.do/t/${encodeURIComponent(t.slug || 'topic')}/${t.id}`; }
function fileSize(n) {
  if (!n && n !== 0) return '';
  return n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : n >= 1024 ? Math.round(n / 1024) + ' KB' : n + ' B';
}

function open(id, user) {
  if (!S.data?.topics.some(t => t.id === id)) return;
  const prev = S.current;
  S.current = id;
  history.replaceState(null, '', location.pathname + location.search + '#t=' + id);
  const t = S.data.topics.find(x => x.id === id);
  if (t && !t.seen) {
    t.seen = 1;
    post('/api/seen', { ids: [id] }).catch(() => {});
  }
  render();
  if (prev !== id) loadReader(id, false);
  if (narrow() && user) {
    if (!$('.app').classList.contains('reading')) history.pushState({ reading: id }, '', location.href);
    $('.app').classList.add('reading');
  }
  rowEls.get(id)?.btn.scrollIntoView({ block: 'nearest' });
}
function closeReader() { $('.app').classList.remove('reading'); }
addEventListener('popstate', closeReader);
$('#back').addEventListener('click', () => (history.state?.reading ? history.back() : closeReader()));

let readerReq = 0;
async function loadReader(id, keepScroll) {
  const req = ++readerReq;
  let t;
  try { t = await api('/api/topic/' + id); } catch { return; }
  if (req !== readerReq || S.current !== id) return;
  const sig = JSON.stringify([t.title, t.html?.length, t.attachments, t.media, t.reply_count]);
  if (keepScroll && sig === S.readerSig) return;
  S.readerSig = sig;
  const top = $('#reader').scrollTop;
  $('#blank').hidden = true;
  $('#post').hidden = false;
  $('#p-title').textContent = t.title || `#${t.id}`;
  const m = t.media || { total: 0, done: 0 };
  $('#p-meta').innerHTML = [
    t.author ? `<span>${esc(t.author)}</span>` : '',
    `<span class="num">${esc(fullTime(t))}</span>`,
    `<span class="c"><span class="sq" style="background:${esc(catColor(t.category_id))}"></span>${esc(catName(t.category_id))}</span>`,
    ...(t.tags || []).map(g => `<span class="tag">${esc(g)}</span>`),
    t.reply_count ? `<span>${t.reply_count} 回复</span>` : '',
    m.total > m.done ? `<span class="saving num">图片附件保存中 ${m.done}/${m.total}</span>` : '',
    `<a href="${esc(topicUrl(t))}" target="_blank" rel="noopener noreferrer">原帖<svg aria-hidden="true"><use href="#i-out"/></svg></a>`,
  ].join('');
  $('#p-files').innerHTML = (t.attachments || []).map(f => {
    const [cls, text] = f.state === 'done' ? ['ok', '已存本地 · ' + fileSize(f.size)]
      : f.state === 'skipped' ? ['', '太大没存' + (f.size ? ' · ' + fileSize(f.size) : '')]
        : f.state === 'failed' ? ['', '没存到'] : ['wait', '保存中'];
    const label = f.state === 'done' ? '下载' : '原链接';
    return `<li class="file"><svg aria-hidden="true"><use href="#i-file"/></svg><span class="n" title="${esc(f.name)}">${esc(f.name)}</span>`
      + `<span class="s ${cls}">${esc(text)}</span><a href="${esc(f.url)}"${f.state === 'done' ? '' : ' target="_blank" rel="noopener noreferrer"'}>`
      + `<svg aria-hidden="true"><use href="#${f.state === 'done' ? 'i-down' : 'i-out'}"/></svg>${label}</a></li>`;
  }).join('');
  const body = $('#p-body');
  if (t.html) {
    body.replaceChildren(makeFrame(t.html));
  } else {
    body.innerHTML = `<p class="p-note">${t.content_gone ? '原帖已删除或没有权限查看，只留下了标题。' : '正文还没补到，扩展取到后会自动出现在这里。'}</p>`;
  }
  $('#reader').scrollTop = keepScroll ? top : 0;
  if (!keepScroll && !narrow()) $('#reader').focus({ preventScroll: true });
}

function frameCss() {
  const v = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  return `
html,body{margin:0;background:transparent;color:${v('--ink')};overflow:hidden;color-scheme:${document.documentElement.dataset.theme === 'day' ? 'light' : 'dark'}}
body{font:16px/1.95 "Noto Sans SC","Microsoft YaHei UI","PingFang SC",sans-serif;overflow-wrap:anywhere;-webkit-font-smoothing:antialiased}
::selection{background:${v('--pick')};color:${v('--pick-ink')}}
body>:first-child{margin-top:0}body>:last-child{margin-bottom:0}
p{margin:0 0 1em}h1,h2,h3,h4{color:${v('--strong')};line-height:1.4;margin:1.6em 0 .6em}h1{font-size:24px}h2{font-size:21px}h3{font-size:18px}h4{font-size:16px}
a{color:${v('--link')};text-underline-offset:3px;text-decoration-thickness:1px}
img{max-width:100%;height:auto;border-radius:6px;vertical-align:middle}
img:not(.emoji){cursor:zoom-in}
img.emoji{width:1.25em;height:1.25em;border-radius:0;vertical-align:-.25em;cursor:auto}
.lightbox-wrapper .meta,.lightbox-wrapper .informations{display:none}
a.attachment{font-weight:600}
code{font-family:"Cascadia Mono",Consolas,monospace;font-size:.86em;background:${v('--code')};color:${v('--code-ink')};padding:.15em .45em;border-radius:5px}
pre{margin:0 0 1em;padding:15px 18px;border-radius:8px;background:${v('--code')};overflow:auto;font-size:13.5px;line-height:1.65;scrollbar-width:thin;scrollbar-color:${v('--dim')} transparent}
pre code{background:none;padding:0;color:${v('--ink')}}
blockquote,aside.quote{margin:0 0 1em;padding:12px 18px;background:${v('--file')};border-radius:8px;color:${v('--sub')}}
aside.quote .title{font-size:13px;margin-bottom:6px}aside.quote .title img{width:20px;height:20px;border-radius:50%}
aside.onebox{margin:0 0 1em;padding:15px 18px;background:${v('--file')};border-radius:8px;font-size:14px;line-height:1.7}
aside.onebox header{font-size:12.5px;color:${v('--sub')}}aside.onebox h3{margin:6px 0;font-size:15.5px}
aside.onebox .thumbnail,aside.onebox .site-icon{max-width:96px;max-height:72px;float:right;margin-left:15px}
aside.onebox::after{content:"";display:block;clear:both}
table{border-collapse:collapse;font-size:14px;margin:0 0 1em}td,th{padding:6px 12px;border-bottom:1px solid ${v('--line')};text-align:left}
details{margin:0 0 1em}summary{cursor:pointer;color:${v('--sub')}}
video{max-width:100%;border-radius:6px;background:#000}
.spoiler,.spoiled{filter:blur(5px);transition:filter .2s}.spoiler:hover,.spoiled:hover{filter:none}
hr{border:0;height:1px;background:${v('--line')};margin:2em 0}
ul,ol{padding-left:1.5em;margin:0 0 1em}li{margin:.2em 0}
`;
}

function makeFrame(html) {
  const f = document.createElement('iframe');
  // 不给 allow-scripts：正文里的脚本一律不跑；allow-same-origin 只用来量高度、接图片点击
  f.setAttribute('sandbox', 'allow-same-origin allow-popups allow-popups-to-escape-sandbox allow-downloads');
  f.setAttribute('referrerpolicy', 'no-referrer');
  f.title = '帖子正文';
  f.srcdoc = `<!doctype html><html><head><meta charset="utf-8"><base target="_blank"><meta name="referrer" content="no-referrer">`
    + `<style>${frameCss()}</style></head><body>${html}</body></html>`;
  f.addEventListener('load', () => {
    const doc = f.contentDocument;
    if (!doc) return;
    const fit = () => { f.style.height = Math.max(24, Math.ceil(doc.body.getBoundingClientRect().height)) + 'px'; };
    fit();
    try { new ResizeObserver(fit).observe(doc.body); } catch { /* 量不到就靠下面几次补量 */ }
    doc.querySelectorAll('img').forEach(img => img.addEventListener('load', fit));
    [300, 1200, 3000].forEach(ms => setTimeout(fit, ms));
    doc.addEventListener('click', e => {
      const a = e.target.closest('a.lightbox');
      const img = e.target.closest('img:not(.emoji):not(.avatar)');
      if (a || (img && !img.closest('a'))) {
        e.preventDefault();
        openLightbox(a ? a.href : img.src, img?.alt);
      }
    });
    doc.addEventListener('keydown', onKey);
  });
  return f;
}
function repaintFrame() {
  const f = $('#p-body iframe');
  if (!f) return;
  const style = f.contentDocument?.querySelector('style');
  if (style) style.textContent = frameCss();
}

/* ---------- 看大图 ---------- */
function openLightbox(src, alt) {
  const box = $('#lightbox');
  box.querySelector('img')?.remove();
  const img = document.createElement('img');
  img.src = src;
  img.alt = alt || '';
  box.prepend(img);
  box.hidden = false;
  $('#lb-close').focus();
}
function closeLightbox() { $('#lightbox').hidden = true; }
$('#lightbox').addEventListener('click', closeLightbox);

/* ---------- 键盘：上下键或 J/K 换帖，/ 搜索，Esc 关闭 ---------- */
function onKey(e) {
  if (e.key === 'Escape') {
    if (!$('#lightbox').hidden) return closeLightbox();
    if ($('.app').classList.contains('reading')) return $('#back').click();
  }
  if (e.target.closest?.('input, textarea') || e.ctrlKey || e.metaKey || e.altKey) return;
  const step = { ArrowDown: 1, j: 1, ArrowUp: -1, k: -1 }[e.key];
  if (step) {
    const ids = [...$('#rows').querySelectorAll('.row')].map(b => Number(b.dataset.id));
    if (!ids.length) return;
    e.preventDefault();
    const i = ids.indexOf(S.current);
    const next = ids[i < 0 ? 0 : Math.min(ids.length - 1, Math.max(0, i + step))];
    open(next, false);
    rowEls.get(next)?.btn.focus({ preventScroll: true });
  } else if (e.key === '/') {
    e.preventDefault();
    $('#q').focus();
  }
}
document.addEventListener('keydown', onKey);

/* ---------- 按住清空本批 ---------- */
(function hold() {
  const btn = $('#hold'), label = btn.querySelector('.hold-label');
  const DURATION = 1000;
  let timer = null, started = 0, hintTimer;
  const start = () => {
    if (timer || btn.dataset.busy) return;
    started = performance.now();
    btn.dataset.holding = '';
    timer = setTimeout(done, DURATION);
  };
  const release = () => {
    if (!timer) return;
    clearTimeout(timer);
    timer = null;
    delete btn.dataset.holding;
    if (performance.now() - started < 300) {
      label.textContent = '按住不放';
      clearTimeout(hintTimer);
      hintTimer = setTimeout(() => { label.textContent = '按住清空本批'; }, 1400);
    }
  };
  async function done() {
    timer = null;
    delete btn.dataset.holding;
    btn.dataset.busy = '';
    label.textContent = '发车';
    await clearBatch();
    label.textContent = '按住清空本批';
    delete btn.dataset.busy;
  }
  btn.addEventListener('pointerdown', e => { if (e.button === 0) { btn.setPointerCapture(e.pointerId); start(); } });
  for (const ev of ['pointerup', 'pointercancel', 'lostpointercapture']) btn.addEventListener(ev, release);
  btn.addEventListener('keydown', e => { if ((e.key === ' ' || e.key === 'Enter') && !e.repeat) { e.preventDefault(); start(); } });
  btn.addEventListener('keyup', e => { if (e.key === ' ' || e.key === 'Enter') release(); });
  btn.addEventListener('blur', release);
  btn.addEventListener('contextmenu', e => e.preventDefault());
})();

async function clearBatch() {
  if (!S.data) return;
  const asOf = S.data.as_of;
  const rows = [...$('#rows').querySelectorAll('.row')];
  if (motionOK() && rows.length) {
    rows.forEach((r, i) => r.style.setProperty('--n', Math.min(i, 24)));
    $('#rows').classList.add('depart');
    await new Promise(r => setTimeout(r, 500 + Math.min(rows.length, 24) * 22));
  }
  if (DEMO) {
    // 演示模式：在页面里清空，好看到清空后的样子
    S.data = { ...S.data, topics: [], count: 0, batch_no: (S.data.batch_no ?? 1) + 1 };
    $('#batch').textContent = `第 ${S.data.batch_no} 批`;
  } else {
    try { await post('/api/clear', { as_of: asOf }); } catch { /* 程序没开就算了，下一轮状态会显示 */ }
  }
  $('#rows').classList.remove('depart');
  S.current = null;
  S.readerSig = null;
  history.replaceState(null, '', location.pathname + location.search);
  $('#post').hidden = true;
  $('#blank').hidden = false;
  closeReader();
  rowEls.clear();
  $('#rows').replaceChildren();
  S.first = true;
  if (DEMO) render(); else await load();
}

/* ---------- 数据 ---------- */
let loading = null;
async function load() {
  if (loading) return loading;
  loading = (async () => {
    try {
      const d = await api('/api/topics');
      S.data = d;
      $('#batch').textContent = `第 ${d.batch_no ?? 1} 批`;
      if (S.current && !d.topics.some(t => t.id === S.current)) S.current = null;
      render();
      if (S.current) loadReader(S.current, true);
    } finally {
      loading = null;
    }
  })();
  return loading;
}

async function tick() {
  try {
    const s = await api('/api/state');
    renderLights(s);
    if (!DEMO && !URL_THEME && s.ui_theme && s.ui_theme !== S.mode) applyTheme(s.ui_theme);
    if (s.rev !== S.rev) {
      S.rev = s.rev;
      await load();
    }
  } catch {
    renderLights(null);
  }
}

(async () => {
  applyTheme(URL_THEME && MODES.includes(URL_THEME) ? URL_THEME : S.mode);
  await tick();
  const want = Number((location.hash.match(/t=(\d+)/) || [])[1] || params.get('open'));
  if (want) open(want, true);   // 手机上带着帖子链接打开时，直接进阅读页
  setInterval(tick, 3000);
})();
