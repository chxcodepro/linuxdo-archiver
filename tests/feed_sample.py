# -*- coding: utf-8 -*-
"""模拟浏览器扩展，把一份按 linux.do 接口格式编的示例数据交给存档程序，用来测接口和页面。
用法：python tests/feed_sample.py
"""
import json
import urllib.request
from pathlib import Path

API = 'http://127.0.0.1:18765'
SAMPLE = json.loads((Path(__file__).with_name('sample_ext_data.json')).read_text(encoding='utf-8'))
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, headers={'X-LDA': '1', 'Content-Type': 'application/json'},
                                 data=None if body is None else json.dumps(body).encode())
    with opener.open(req, timeout=10) as r:
        return json.loads(r.read())


work = call('GET', '/api/ext/work')
print('派活：', {k: (len(v) if isinstance(v, list) else v) for k, v in work.items()})

call('POST', '/api/ext/prefs', dict(SAMPLE['prefs'], logged_in=True, username='test'))
call('POST', '/api/ext/categories', {'categories': [
    {'id': c[0], 'name': c[1], 'color': c[2], 'parent_category_id': c[3], 'slug': c[4]} for c in SAMPLE['categories']]})

topics = []
for t in SAMPLE['topics']:
    t = dict(t)
    t['posters'] = [{'description': '原始发帖人', 'user_id': t.pop('op')}]
    topics.append(t)
users = [{'id': u[0], 'username': u[1]} for u in SAMPLE['users']]
requested = sorted(set(work['detail_ids']) | {t['id'] for t in topics})
call('POST', '/api/ext/details', {'requested': requested, 'topics': topics, 'users': users})

for c in SAMPLE['contents']:
    call('POST', '/api/ext/content', c)

work = call('GET', '/api/ext/work')
print('补完后再派活：', {k: (len(v) if isinstance(v, list) else v) for k, v in work.items()})
state = call('GET', '/api/state')
print('状态：', state['pending'])
d = call('GET', '/api/topics?view=batch')
print('本批：', d['counts'], [(t['id'], t['state'], (t['title'] or '')[:16]) for t in d['topics']])
