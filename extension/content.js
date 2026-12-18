// LINUX DO 新帖存档助手：页面脚本
// 1. 把页面里的登录 key 交给后台，存档程序用它以你的身份收推送
// 2. 后台直接请求被 CF 拦下时，借这个页面代发请求（同源，自带登录状态和 CF 通行凭证）
(() => {
  const key = document.querySelector('meta[name="shared_session_key"]')?.content;
  if (key) chrome.runtime.sendMessage({ type: 'session', key }).catch(() => {});

  chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
    if (msg?.type === 'ld-key') {
      sendResponse({ key: document.querySelector('meta[name="shared_session_key"]')?.content || null });
      return;
    }
    if (msg?.type !== 'ld-fetch') return;
    const method = msg.method || 'GET';
    const headers = msg.accept === 'html' ? { Accept: 'text/html' }
      : msg.accept === 'file' ? {}
        : { Accept: 'application/json', 'X-Requested-With': 'XMLHttpRequest', 'Discourse-Track-View': 'false' };
    fetch(msg.path, { method, headers, credentials: 'same-origin', cache: 'no-store' })
      .then(async res => sendResponse({
        status: res.status,
        url: res.url,
        cf: res.status === 403 && !!res.headers.get('cf-mitigated'),
        retryAfter: Number(res.headers.get('Retry-After') || 0),
        text: method === 'HEAD' ? '' : await res.text(),
      }))
      .catch(err => sendResponse({ error: String(err) }));
    return true;
  });
})();
