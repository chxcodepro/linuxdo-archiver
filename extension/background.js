// LINUX DO 新帖存档助手：后台
// 每 30 秒问一次本机存档程序要补哪些帖子，用你在 Chrome 里的登录状态去 linux.do 取标题和首帖正文，再交回去。
// 声明了 background 权限：Chrome 关掉所有窗口后仍在后台运行（托盘图标），这里照样每 30 秒干活。
const API = 'http://127.0.0.1:18765';
const LD = 'https://linux.do';
const JSON_HEADERS = { Accept: 'application/json', 'X-Requested-With': 'XMLHttpRequest', 'Discourse-Track-View': 'false' };
const DIRECT_RETRY = 10 * 60e3;          // 后台直接请求被 CF 拦下后，隔 10 分钟再试
const TEMP_WINDOW_COOLDOWN = 15 * 60e3;  // 需要时开一个最小化的 linux.do 窗口过验证，最多 15 分钟一次
const TEMP_WINDOW_KEEP = 60e3;           // 临时窗口至少留 1 分钟，让验证跑完
const KEY_RETRY = 30 * 60e3;             // 拉首页找登录 key 失败后，隔 30 分钟再试
const GAP = 1500;                        // 两次请求之间的间隔

const sleep = ms => new Promise(r => setTimeout(r, ms));
class CfBlocked extends Error { constructor() { super('cf'); } }
class RateLimited extends Error { constructor(wait) { super('rate'); this.wait = wait || 60; } }
const session = {
  get: keys => chrome.storage.session.get(keys),
  set: obj => chrome.storage.session.set(obj),
};

async function api(method, path, body) {
  try {
    const res = await fetch(API + path, {
      method,
      headers: { 'X-LDA': '1', 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    return res.ok ? await res.json() : null;
  } catch {
    return null; // 存档程序没在运行
  }
}

/* ---------- 访问 linux.do：先后台直连，被 CF 拦了就借 linux.do 页面代发 ---------- */
let lastVia = null;

async function direct(path, accept, method = 'GET') {
  const res = await fetch(LD + path, {
    method,
    headers: accept === 'html' ? { Accept: 'text/html' } : accept === 'file' ? {} : JSON_HEADERS,
    credentials: 'include',
    cache: 'no-store',
  });
  if (res.status === 403 && res.headers.get('cf-mitigated')) throw new CfBlocked();
  if (res.status === 429) throw new RateLimited(Number(res.headers.get('Retry-After')));
  return { status: res.status, url: res.url, text: method === 'HEAD' ? '' : await res.text() };
}

async function ldTabs() {
  const tabs = await chrome.tabs.query({ url: 'https://linux.do/*' });
  return tabs.filter(t => t.status === 'complete' && !t.discarded);
}

async function viaTab(tab, path, accept, method) {
  let r;
  try {
    r = await chrome.tabs.sendMessage(tab.id, { type: 'ld-fetch', path, accept, method });
  } catch {
    return null; // 这个页面里没有页面脚本（扩展装上之前就打开的），换下一个
  }
  if (!r || r.error) return null;
  if (r.cf) throw new CfBlocked();
  if (r.status === 429) throw new RateLimited(r.retryAfter);
  return r;
}

async function tempTab() {
  const s = await session.get(['tempWin', 'tempAt']);
  if (s.tempWin != null) {
    try {
      const w = await chrome.windows.get(s.tempWin, { populate: true });
      const t = w.tabs?.[0];
      return t?.status === 'complete' ? t : null;
    } catch {
      await session.set({ tempWin: null });
    }
  }
  if (Date.now() - (s.tempAt || 0) < TEMP_WINDOW_COOLDOWN) return null;
  const w = await chrome.windows.create({ url: LD + '/latest', state: 'minimized', focused: false });
  await session.set({ tempWin: w.id, tempAt: Date.now() });
  const tabId = w.tabs[0].id;
  for (let i = 0; i < 40; i++) {
    await sleep(500);
    const t = await chrome.tabs.get(tabId).catch(() => null);
    if (!t) return null;
    if (t.status === 'complete') {
      await sleep(1500);
      return t;
    }
  }
  return null;
}

async function closeTemp() {
  const s = await session.get(['tempWin', 'tempAt']);
  if (s.tempWin == null || Date.now() - (s.tempAt || 0) < TEMP_WINDOW_KEEP) return;
  await chrome.windows.remove(s.tempWin).catch(() => {});
  await session.set({ tempWin: null });
}

async function ld(path, accept = 'json', method = 'GET') {
  const { cfAt } = await session.get(['cfAt']);
  if (!cfAt || Date.now() - cfAt > DIRECT_RETRY) {
    try {
      const r = await direct(path, accept, method);
      lastVia = 'direct';
      if (cfAt) await session.set({ cfAt: 0 });
      return r;
    } catch (e) {
      if (!(e instanceof CfBlocked)) throw e;
      await session.set({ cfAt: Date.now() });
    }
  }
  for (const tab of await ldTabs()) {
    const r = await viaTab(tab, path, accept, method);
    if (r) { lastVia = 'tab'; return r; }
  }
  const t = await tempTab();
  if (t) {
    const r = await viaTab(t, path, accept, method);
    if (r) { lastVia = 'temp'; return r; }
  }
  throw new CfBlocked();
}

/* ---------- 各项活 ---------- */
const sendKey = key => api('POST', '/api/ext/session', { key });

async function refreshKey() {
  for (const tab of await ldTabs()) {
    try {
      const r = await chrome.tabs.sendMessage(tab.id, { type: 'ld-key' });
      if (r?.key) return sendKey(r.key);
    } catch { /* 没有页面脚本 */ }
  }
  const { keyTriedAt } = await session.get(['keyTriedAt']);
  if (keyTriedAt && Date.now() - keyTriedAt < KEY_RETRY) return;
  await session.set({ keyTriedAt: Date.now() });
  const r = await ld('/latest', 'html');
  const m = r.text.match(/<meta name="shared_session_key" content="([^"]+)"/);
  if (m) await sendKey(m[1]);
}

async function syncPrefs() {
  const r = await ld('/session/current.json');
  if (r.status === 404 || r.status === 403) {
    await api('POST', '/api/ext/prefs', { logged_in: false });
    return;
  }
  if (r.status !== 200) throw new Error('session ' + r.status);
  const u = JSON.parse(r.text).current_user || {};
  await api('POST', '/api/ext/prefs', {
    logged_in: true,
    username: u.username,
    muted_category_ids: u.muted_category_ids || [],
    indirectly_muted_category_ids: u.indirectly_muted_category_ids || [],
    muted_tag_ids: (u.muted_tags || []).map(t => (typeof t === 'object' ? t.id : null)).filter(x => typeof x === 'number'),
  });
}

async function syncCategories() {
  const r = await ld('/site.json');
  if (r.status !== 200) throw new Error('site ' + r.status);
  const j = JSON.parse(r.text);
  await api('POST', '/api/ext/categories', {
    categories: (j.categories || []).map(c => ({
      id: c.id, name: c.name, color: c.color, parent_category_id: c.parent_category_id, slug: c.slug,
    })),
  });
}

async function doDetails(ids) {
  const r = await ld('/latest.json?topic_ids=' + ids.join(','));
  if (r.status !== 200) throw new Error('latest ' + r.status);
  const j = JSON.parse(r.text);
  await api('POST', '/api/ext/details', { requested: ids, topics: j.topic_list?.topics || [], users: j.users || [] });
}

async function doContent(id) {
  const r = await ld(`/posts/by_number/${id}/1.json`);
  if (r.status === 200) {
    const p = JSON.parse(r.text);
    await api('POST', '/api/ext/content', { id, ok: true, cooked: p.cooked, raw: p.raw });
  } else {
    await api('POST', '/api/ext/content', { id, ok: false, status: r.status });
  }
}

// 附件短链（linux.do/uploads/short-url/...）跟着跳转拿到 CDN 上的真实地址，交给程序去下载
async function doResolve(urls) {
  const map = {};
  for (const url of urls) {
    if (!url.startsWith(LD + '/')) { map[url] = null; continue; }
    try {
      const r = await ld(url.slice(LD.length), 'file', 'HEAD');
      map[url] = r.status === 200 && r.url && !r.url.startsWith(LD + '/') ? r.url : null;
    } catch (e) {
      if (e instanceof CfBlocked || e instanceof RateLimited) throw e;
      map[url] = null;
    }
    await sleep(GAP);
  }
  await api('POST', '/api/ext/resolved', { map });
}

/* ---------- 每 30 秒一轮 ---------- */
let busy = false;
async function tick() {
  if (busy) return;
  busy = true;
  lastVia = null;
  const report = { ok: true };
  let daemonUp = true;
  try {
    const { pauseUntil } = await session.get(['pauseUntil']);
    if (pauseUntil && Date.now() < pauseUntil) {
      report.ok = false;
      report.error = 'rate';
      return;
    }
    const work = await api('GET', '/api/ext/work');
    if (!work) { daemonUp = false; return; }
    if (work.need_prefs) await syncPrefs();
    if (work.need_categories) await syncCategories();
    if (work.need_key) await refreshKey();
    if (work.detail_ids.length) await doDetails(work.detail_ids);
    for (const id of work.content_ids) {
      await sleep(GAP);
      await doContent(id);
    }
    if (work.resolve_urls?.length) await doResolve(work.resolve_urls);
  } catch (e) {
    report.ok = false;
    report.error = e instanceof CfBlocked ? 'cf' : e instanceof RateLimited ? 'rate' : String(e?.message || e).slice(0, 200);
    if (e instanceof RateLimited) await session.set({ pauseUntil: Date.now() + e.wait * 1000 });
  } finally {
    if (daemonUp) {
      report.via = lastVia;
      report.cf = !!(await session.get(['cfAt'])).cfAt;
      await api('POST', '/api/ext/status', report);
    }
    await closeTemp();
    busy = false;
  }
}

async function ensureAlarm(runNow) {
  if (!(await chrome.alarms.get('tick'))) chrome.alarms.create('tick', { periodInMinutes: 0.5 });
  if (runNow) tick();
}

chrome.runtime.onInstalled.addListener(() => ensureAlarm(true));
chrome.runtime.onStartup.addListener(() => ensureAlarm(true));
chrome.alarms.onAlarm.addListener(a => { if (a.name === 'tick') tick(); });
chrome.runtime.onMessage.addListener(msg => {
  if (msg?.type === 'session' && msg.key) sendKey(msg.key).then(() => tick());
});
ensureAlarm(false);
