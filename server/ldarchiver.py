# -*- coding: utf-8 -*-
"""LINUX DO 新帖存档：常驻程序

- 长轮询 ping.ldstatic.com 的推送（/new 频道），新帖一出来就记下 id、分区、标签和发帖时间
- 在 127.0.0.1 上提供查看页面和接口；浏览器扩展通过接口补标题和首帖正文
- 只依赖 Python 标准库
"""
import json
import logging
import mimetypes
import os
import re
import socket
import sqlite3
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

import media
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from logging.handlers import RotatingFileHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC = Path(__file__).resolve().parent / 'static'  # 打包后在 _internal/static


def _data_dir():
    if os.environ.get('LDA_DATA'):
        return Path(os.environ['LDA_DATA'])
    if getattr(sys, 'frozen', False):  # 打包成 exe 后，数据放在 exe 旁边
        return Path(sys.executable).resolve().parent / 'data'
    return ROOT / 'data'


DATA = _data_dir()
HOST = '127.0.0.1'
PORT = int(os.environ.get('LDA_PORT', '18765'))
MB_URL = 'https://ping.ldstatic.com/message-bus/{cid}/poll'
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')

GAP_CAP = 3000          # 断线太久时，最多回补最近这么多个帖子 id
KEY_MAX_AGE = 6 * 3600  # 登录 key 用了这么久就让扩展刷新一次
PREFS_MAX_AGE = 1800    # 屏蔽设置多久同步一次
CATS_MAX_AGE = 86400    # 分区列表多久同步一次
RETRY_GAP = 120         # 同一个帖子两次补全之间至少隔这么久（秒）
DETAIL_TRIES = 3        # 补标题失败几次后放弃
GAP_TRIES = 2           # 缺号探测几次没找到就丢掉
CONTENT_TRIES = 3       # 补正文失败几次后放弃
EXT_STALE = 150         # 扩展超过这么久没来，就算没连上
DETAIL_BATCH = 30       # latest.json 每页 30 条
CONTENT_BATCH = 4
THEMES = ('auto', 'day', 'night')  # 查看页面的主题：按时间自动、日屏、夜屏

log = logging.getLogger('ldarchiver')

SCHEMA = """
CREATE TABLE IF NOT EXISTS topics (
  id INTEGER PRIMARY KEY,
  category_id INTEGER,
  tag_ids TEXT,
  tags TEXT,
  created_at TEXT,
  received_at REAL NOT NULL,
  source TEXT NOT NULL,
  state TEXT NOT NULL DEFAULT 'pending',
  title TEXT,
  slug TEXT,
  author TEXT,
  author_name TEXT,
  posts_count INTEGER,
  reply_count INTEGER,
  like_count INTEGER,
  views INTEGER,
  detail_at REAL,
  detail_tries INTEGER NOT NULL DEFAULT 0,
  cooked TEXT,
  raw TEXT,
  content_at REAL,
  content_try_at REAL,
  content_tries INTEGER NOT NULL DEFAULT 0,
  content_gone INTEGER NOT NULL DEFAULT 0,
  in_batch INTEGER NOT NULL DEFAULT 1,
  seen INTEGER NOT NULL DEFAULT 0,
  starred INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS topics_batch ON topics(in_batch, id);
CREATE TABLE IF NOT EXISTS gaps (
  id INTEGER PRIMARY KEY,
  added_at REAL NOT NULL,
  tried_at REAL,
  tries INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS cleared (id INTEGER PRIMARY KEY, at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS categories (
  id INTEGER PRIMARY KEY, name TEXT, color TEXT, parent INTEGER, slug TEXT
);
CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT);
-- 正文里要存到本地的文件：同一网址只下一次
CREATE TABLE IF NOT EXISTS media (
  url TEXT PRIMARY KEY,
  kind TEXT,
  final_url TEXT,
  state TEXT NOT NULL,          -- resolve 等扩展解析短链 / pending 等下载 / done / failed / skipped（太大）
  path TEXT,
  size INTEGER,
  mime TEXT,
  tries INTEGER NOT NULL DEFAULT 0,
  try_at REAL,
  added_at REAL
);
CREATE TABLE IF NOT EXISTS topic_media (
  topic_id INTEGER NOT NULL, url TEXT NOT NULL, kind TEXT NOT NULL, name TEXT,
  PRIMARY KEY (topic_id, url, kind)
);
"""

LIST_FIELDS = ('id, category_id, tags, created_at, received_at, source, state, title, slug, author, '
               'author_name, posts_count, reply_count, like_count, views, seen, excerpt, '
               '(cooked IS NOT NULL) AS has_content, content_gone, '
               "(SELECT COUNT(*) FROM topic_media m WHERE m.topic_id=topics.id AND m.kind='image') AS images, "
               "(SELECT COUNT(*) FROM topic_media m WHERE m.topic_id=topics.id AND m.kind='attachment') AS files")


class Store:
    """SQLite 存储。所有读写都在一把锁里，连接跨线程共用。"""

    def __init__(self, path):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(str(path), check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA synchronous=NORMAL')
        self.db.executescript(SCHEMA)
        cols = {r['name'] for r in self.db.execute('PRAGMA table_info(topics)')}
        if 'excerpt' not in cols:
            self.db.execute('ALTER TABLE topics ADD COLUMN excerpt TEXT')
        self.rev = int(time.time() * 1000)
        self.media_dir = Path(path).parent / 'media'
        self.on_media = None  # 有新文件要下载时叫醒下载线程
        self._backfill_media()

    def _backfill_media(self):
        """老版本存下来的正文还没登记图片和附件，补登记一次。"""
        with self.lock:
            rows = self.db.execute(
                'SELECT id, cooked, raw FROM topics WHERE cooked IS NOT NULL '
                'AND id NOT IN (SELECT DISTINCT topic_id FROM topic_media)').fetchall()
            for r in rows:
                self._index_media(r['id'], r['cooked'])
                self.db.execute('UPDATE topics SET excerpt=? WHERE id=? AND excerpt IS NULL',
                                (media.make_excerpt(r['raw']), r['id']))

    def bump(self):
        self.rev += 1

    # ---- kv ----
    def kv(self, k, default=None):
        with self.lock:
            row = self.db.execute('SELECT v FROM kv WHERE k=?', (k,)).fetchone()
            return row['v'] if row else default

    def set_kv(self, k, v):
        with self.lock:
            self.db.execute('INSERT INTO kv(k, v) VALUES(?, ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v', (k, str(v)))

    def kv_json(self, k, default=None):
        v = self.kv(k)
        if v is None:
            return default
        try:
            return json.loads(v)
        except ValueError:
            return default

    # ---- 推送进来的新帖 ----
    def _muted(self, category_id, tag_ids):
        prefs = self.kv_json('prefs', {}) or {}
        cats = set(prefs.get('muted_category_ids') or []) | set(prefs.get('indirectly_muted_category_ids') or [])
        tags = set(prefs.get('muted_tag_ids') or [])
        return (category_id in cats) or bool(tags & set(tag_ids))

    def add_push(self, topic_id, payload):
        topic_id = int(topic_id)
        category_id = payload.get('category_id')
        tag_ids = [t.get('id') if isinstance(t, dict) else t for t in (payload.get('tags') or [])]
        with self.lock:
            self._note_max(topic_id)
            self.db.execute('DELETE FROM gaps WHERE id=?', (topic_id,))
            if self.db.execute('SELECT 1 FROM cleared WHERE id=?', (topic_id,)).fetchone():
                return False
            if self.db.execute('SELECT 1 FROM topics WHERE id=?', (topic_id,)).fetchone():
                return False
            if self._muted(category_id, tag_ids):
                return False
            self.db.execute(
                'INSERT INTO topics(id, category_id, tag_ids, created_at, received_at, source, state) '
                'VALUES(?, ?, ?, ?, ?, ?, ?)',
                (topic_id, category_id, json.dumps(tag_ids), payload.get('created_at'), time.time(), 'push', 'pending'))
            self.bump()
            return True

    def _note_max(self, topic_id):
        """记录见过的最大帖子 id；跳号的部分记进 gaps，等扩展去确认是不是漏了。"""
        cur = self.kv('max_topic_id')
        if cur is None:
            self.set_kv('max_topic_id', topic_id)
            return
        cur = int(cur)
        if topic_id <= cur:
            return
        start = max(cur + 1, topic_id - GAP_CAP)
        now = time.time()
        if start < topic_id:
            self.db.executemany(
                'INSERT OR IGNORE INTO gaps(id, added_at) SELECT ?, ? '
                'WHERE NOT EXISTS (SELECT 1 FROM topics WHERE id=?) AND NOT EXISTS (SELECT 1 FROM cleared WHERE id=?)',
                [(i, now, i, i) for i in range(start, topic_id)])
        self.set_kv('max_topic_id', topic_id)

    # ---- 给扩展派活 ----
    def work(self):
        now = time.time()
        with self.lock:
            detail_ids = [r['id'] for r in self.db.execute(
                "SELECT id FROM topics WHERE state='pending' AND detail_tries<? AND (detail_at IS NULL OR detail_at<?) "
                'ORDER BY id DESC LIMIT ?', (DETAIL_TRIES, now - RETRY_GAP, DETAIL_BATCH))]
            if len(detail_ids) < DETAIL_BATCH:
                detail_ids += [r['id'] for r in self.db.execute(
                    'SELECT id FROM gaps WHERE tries<? AND added_at<? AND (tried_at IS NULL OR tried_at<?) '
                    'ORDER BY id DESC LIMIT ?', (GAP_TRIES, now - 30, now - RETRY_GAP, DETAIL_BATCH - len(detail_ids)))]
            content_ids = [r['id'] for r in self.db.execute(
                "SELECT id FROM topics WHERE state='ok' AND cooked IS NULL AND content_gone=0 AND content_tries<? "
                'AND (content_try_at IS NULL OR content_try_at<?) ORDER BY id DESC LIMIT ?',
                (CONTENT_TRIES, now - RETRY_GAP, CONTENT_BATCH))]
            resolve_urls = [r['url'] for r in self.db.execute(
                "SELECT url FROM media WHERE state='resolve' AND tries<? AND (try_at IS NULL OR try_at<?) "
                'ORDER BY added_at DESC LIMIT 10', (media.TRIES, now - media.RETRY_GAP))]
            key_at = float(self.kv('key_at', '0'))
            need_key = (not self.kv('shared_key')) or self.kv('key_state') == 'invalid' or now - key_at > KEY_MAX_AGE
            return {
                'detail_ids': detail_ids,
                'content_ids': content_ids,
                'resolve_urls': resolve_urls,
                'need_key': need_key,
                'need_prefs': now - float(self.kv('prefs_at', '0')) > PREFS_MAX_AGE,
                'need_categories': now - float(self.kv('cats_at', '0')) > CATS_MAX_AGE,
            }

    def pending_counts(self):
        with self.lock:
            d = self.db.execute("SELECT COUNT(*) FROM topics WHERE state='pending'").fetchone()[0]
            g = self.db.execute('SELECT COUNT(*) FROM gaps WHERE tries<?', (GAP_TRIES,)).fetchone()[0]
            c = self.db.execute("SELECT COUNT(*) FROM topics WHERE state='ok' AND cooked IS NULL AND content_gone=0 "
                                'AND content_tries<?', (CONTENT_TRIES,)).fetchone()[0]
            m = self.db.execute("SELECT COUNT(*) FROM media WHERE state IN ('resolve', 'pending') AND tries<?",
                                (media.TRIES,)).fetchone()[0]
            return {'details': d, 'gaps': g, 'content': c, 'media': m}

    # ---- 扩展交回来的结果 ----
    def apply_details(self, requested, topics, users):
        names = {u.get('id'): (u.get('username'), u.get('name')) for u in users or [] if isinstance(u, dict)}
        now = time.time()
        got = set()
        with self.lock:
            for t in topics or []:
                try:
                    tid = int(t['id'])
                except (KeyError, TypeError, ValueError):
                    continue
                got.add(tid)
                self.db.execute('DELETE FROM gaps WHERE id=?', (tid,))
                if self.db.execute('SELECT 1 FROM cleared WHERE id=?', (tid,)).fetchone():
                    continue
                posters = t.get('posters') or []
                op = next((p for p in posters if '原始' in (p.get('description') or '') or
                           'Original' in (p.get('description') or '')), posters[0] if posters else None)
                author, author_name = names.get(op.get('user_id'), (None, None)) if op else (None, None)
                tags = [x.get('name') if isinstance(x, dict) else x for x in (t.get('tags') or [])]
                tag_ids = [x.get('id') for x in (t.get('tags') or []) if isinstance(x, dict)]
                vals = dict(title=t.get('title'), slug=t.get('slug'), category_id=t.get('category_id'),
                            tags=json.dumps(tags, ensure_ascii=False), created_at=t.get('created_at'),
                            author=author, author_name=author_name, posts_count=t.get('posts_count'),
                            reply_count=t.get('reply_count'), like_count=t.get('like_count'), views=t.get('views'))
                exists = self.db.execute('SELECT 1 FROM topics WHERE id=?', (tid,)).fetchone()
                if exists:
                    self.db.execute(
                        "UPDATE topics SET title=:title, slug=:slug, category_id=:category_id, tags=:tags, "
                        "created_at=COALESCE(created_at, :created_at), author=:author, author_name=:author_name, "
                        "posts_count=:posts_count, reply_count=:reply_count, like_count=:like_count, views=:views, "
                        "state='ok', detail_at=:now WHERE id=:id", dict(vals, now=now, id=tid))
                else:
                    self.db.execute(
                        'INSERT INTO topics(id, category_id, tag_ids, tags, created_at, received_at, source, state, title, '
                        'slug, author, author_name, posts_count, reply_count, like_count, views, detail_at) '
                        "VALUES(:id, :category_id, :tag_ids, :tags, :created_at, :now, 'gap', 'ok', :title, :slug, "
                        ':author, :author_name, :posts_count, :reply_count, :like_count, :views, :now)',
                        dict(vals, id=tid, now=now, tag_ids=json.dumps(tag_ids)))
            for tid in set(int(x) for x in requested or []) - got:
                row = self.db.execute('SELECT state, detail_tries FROM topics WHERE id=?', (tid,)).fetchone()
                if row and row['state'] == 'pending':
                    tries = row['detail_tries'] + 1
                    self.db.execute('UPDATE topics SET detail_tries=?, detail_at=?, state=? WHERE id=?',
                                    (tries, now, 'missing' if tries >= DETAIL_TRIES else 'pending', tid))
                else:
                    g = self.db.execute('SELECT tries FROM gaps WHERE id=?', (tid,)).fetchone()
                    if g and g['tries'] + 1 >= GAP_TRIES:
                        self.db.execute('DELETE FROM gaps WHERE id=?', (tid,))
                    elif g:
                        self.db.execute('UPDATE gaps SET tries=tries+1, tried_at=? WHERE id=?', (now, tid))
            self.bump()
        return len(got)

    def apply_content(self, tid, ok, cooked=None, raw=None, status=None):
        now = time.time()
        with self.lock:
            if ok:
                self.db.execute('UPDATE topics SET cooked=?, raw=?, excerpt=?, content_at=? WHERE id=?',
                                (cooked, raw, media.make_excerpt(raw), now, tid))
                self._index_media(tid, cooked)
            elif status in (403, 404, 410):
                # 帖子被删了或没权限看，不再重试
                self.db.execute('UPDATE topics SET content_gone=1, content_try_at=? WHERE id=?', (now, tid))
            else:
                self.db.execute('UPDATE topics SET content_tries=content_tries+1, content_try_at=? WHERE id=?', (now, tid))
            self.bump()

    def set_categories(self, cats):
        with self.lock:
            self.db.execute('DELETE FROM categories')
            self.db.executemany('INSERT OR REPLACE INTO categories(id, name, color, parent, slug) VALUES(?, ?, ?, ?, ?)',
                                [(c.get('id'), c.get('name'), c.get('color'), c.get('parent_category_id'), c.get('slug'))
                                 for c in cats if isinstance(c, dict) and c.get('id') is not None])
            self.set_kv('cats_at', time.time())
            self.bump()

    def set_prefs(self, prefs):
        with self.lock:
            self.set_kv('prefs', json.dumps(prefs))
            self.set_kv('prefs_at', time.time())
            # 新屏蔽的分区、标签，本批里还没看的直接去掉
            cats = set(prefs.get('muted_category_ids') or []) | set(prefs.get('indirectly_muted_category_ids') or [])
            tags = set(prefs.get('muted_tag_ids') or [])
            drop = []
            for r in self.db.execute('SELECT id, category_id, tag_ids FROM topics'):
                try:
                    tids = set(json.loads(r['tag_ids'] or '[]'))
                except ValueError:
                    tids = set()
                if r['category_id'] in cats or tids & tags:
                    drop.append(r['id'])
            if drop:
                self.db.executemany('DELETE FROM topics WHERE id=?', [(i,) for i in drop])
                gone = self._drop_media(drop)
                self.bump()
        if drop:
            self._remove_files(gone)

    # ---- 图片、附件 ----
    def _index_media(self, tid, cooked):
        """登记正文里要存到本地的文件（调用方已持锁）。"""
        now = time.time()
        added = False
        for url, kind, name in media.extract(cooked):
            self.db.execute('INSERT OR IGNORE INTO topic_media(topic_id, url, kind, name) VALUES(?, ?, ?, ?)',
                            (tid, url, kind, name))
            cur = self.db.execute('INSERT OR IGNORE INTO media(url, kind, state, added_at) VALUES(?, ?, ?, ?)',
                                  (url, kind, 'resolve' if media.needs_resolve(url) else 'pending', now))
            added = added or cur.rowcount > 0
        if added and self.on_media:
            self.on_media()

    def next_media(self):
        """下载线程取下一个要下载的文件，并先记下尝试时间，免得重复取。"""
        now = time.time()
        with self.lock:
            r = self.db.execute(
                "SELECT url, kind, final_url FROM media WHERE state='pending' AND tries<? "
                'AND (try_at IS NULL OR try_at<?) ORDER BY added_at DESC LIMIT 1',
                (media.TRIES, now - media.RETRY_GAP)).fetchone()
            if not r:
                return None
            self.db.execute('UPDATE media SET try_at=? WHERE url=?', (now, r['url']))
            return dict(r)

    def media_result(self, url, state, path=None, size=None, mime=None):
        with self.lock:
            if state == 'retry':
                self.db.execute('UPDATE media SET tries=tries+1, try_at=? WHERE url=?', (time.time(), url))
                self.db.execute("UPDATE media SET state='failed' WHERE url=? AND tries>=?", (url, media.TRIES))
            else:
                self.db.execute('UPDATE media SET state=?, path=COALESCE(?, path), size=COALESCE(?, size), '
                                'mime=COALESCE(?, mime) WHERE url=?', (state, path, size, mime, url))
            self.bump()

    def apply_resolved(self, mapping):
        """扩展把附件短链解析成了 CDN 地址（解析不了的给 None）。"""
        now = time.time()
        with self.lock:
            for url, final in (mapping or {}).items():
                if isinstance(final, str) and final.startswith(('http://', 'https://')) and not media.needs_resolve(final):
                    self.db.execute("UPDATE media SET final_url=?, state='pending', tries=0, try_at=NULL "
                                    "WHERE url=? AND state='resolve'", (final, url))
                else:
                    self.db.execute("UPDATE media SET tries=tries+1, try_at=? WHERE url=? AND state='resolve'", (now, url))
                    self.db.execute("UPDATE media SET state='failed' WHERE url=? AND state='resolve' AND tries>=?",
                                    (url, media.TRIES))
            self.bump()
        if self.on_media:
            self.on_media()

    def _drop_media(self, ids):
        """删掉这些帖子的文件登记，返回已经没有帖子用到的本地文件（调用方已持锁）。"""
        self.db.executemany('DELETE FROM topic_media WHERE topic_id=?', [(i,) for i in ids])
        orphans = self.db.execute('SELECT url, path FROM media WHERE url NOT IN (SELECT url FROM topic_media)').fetchall()
        self.db.execute('DELETE FROM media WHERE url NOT IN (SELECT url FROM topic_media)')
        return [r['path'] for r in orphans if r['path']]

    def _remove_files(self, paths):
        for p in paths:
            try:
                (self.media_dir / p).unlink(missing_ok=True)
            except OSError:
                log.warning('删不掉文件：%s', p)

    # ---- 页面用 ----
    def list_topics(self):
        with self.lock:
            rows = [dict(r) for r in self.db.execute(f'SELECT {LIST_FIELDS} FROM topics ORDER BY id DESC')]
            cats = {r['id']: dict(r) for r in self.db.execute('SELECT id, name, color, parent, slug FROM categories')}
        for r in rows:
            r['tags'] = json.loads(r['tags']) if r['tags'] else []
        return {'topics': rows, 'categories': cats, 'count': len(rows), 'batch_no': int(self.kv('batch_no', '1')),
                'as_of': time.time(), 'rev': self.rev}

    def batch_count(self):
        with self.lock:
            return self.db.execute('SELECT COUNT(*) FROM topics').fetchone()[0]

    def topic(self, tid):
        with self.lock:
            r = self.db.execute('SELECT * FROM topics WHERE id=?', (tid,)).fetchone()
            return dict(r) if r else None

    def reader(self, tid):
        """右边阅读区用：正文里已经下载的图片、附件换成本地地址，另外列出附件。"""
        with self.lock:
            r = self.db.execute('SELECT * FROM topics WHERE id=?', (tid,)).fetchone()
            if not r:
                return None
            t = dict(r)
            files = [dict(x) for x in self.db.execute(
                'SELECT tm.url, tm.kind, tm.name, m.state, m.path, m.size, m.mime FROM topic_media tm '
                'LEFT JOIN media m ON m.url=tm.url WHERE tm.topic_id=?', (tid,))]
        local = {}
        for f in files:
            if f['state'] == 'done' and f['path']:
                href = '/media/' + f['path']
                if f['kind'] == 'attachment' and f['name']:
                    href += '?name=' + urllib.parse.quote(f['name'])
                local[f['url']] = href
        t['tags'] = json.loads(t['tags']) if t['tags'] else []
        t['html'] = media.render(t.pop('cooked'), local) if r['cooked'] else None
        t.pop('raw', None)
        t['attachments'] = [{'name': f['name'] or f['url'].rsplit('/', 1)[-1], 'url': local.get(f['url']) or f['url'],
                             'state': f['state'], 'size': f['size']} for f in files if f['kind'] == 'attachment']
        saved = [f for f in files if f['kind'] in ('image', 'attachment', 'video')]
        t['media'] = {'total': len(saved), 'done': sum(1 for f in saved if f['state'] == 'done')}
        return t

    def media_file(self, rel):
        """/media/ 下的文件：只认库里登记过的，返回 (路径, 类型)。"""
        with self.lock:
            r = self.db.execute("SELECT path, mime FROM media WHERE path=? AND state='done'", (rel,)).fetchone()
        return (self.media_dir / r['path'], r['mime']) if r else (None, None)

    def set_seen(self, ids, seen=True):
        with self.lock:
            self.db.executemany('UPDATE topics SET seen=? WHERE id=?', [(1 if seen else 0, int(i)) for i in ids])
            self.bump()

    def clear_batch(self, as_of):
        """这批看完了：全部删掉，连同存下来的图片附件。as_of 之后才到的帖子留给下一批。"""
        now = time.time()
        with self.lock:
            ids = [r['id'] for r in self.db.execute('SELECT id FROM topics WHERE received_at<=?', (as_of,))]
            self.db.executemany('INSERT OR REPLACE INTO cleared(id, at) VALUES(?, ?)', [(i, now) for i in ids])
            self.db.execute('DELETE FROM topics WHERE received_at<=?', (as_of,))
            gone = self._drop_media(ids)
            if ids:
                self.set_kv('batch_no', int(self.kv('batch_no', '1')) + 1)
            self.bump()
        self._remove_files(gone)
        return len(ids)

    def housekeeping(self):
        now = time.time()
        with self.lock:
            self.db.execute('DELETE FROM gaps WHERE added_at<?', (now - 3 * 86400,))
            self.db.execute('DELETE FROM cleared WHERE at<?', (now - 30 * 86400,))


class Poller(threading.Thread):
    """长轮询推送。拿到 /new 频道的新帖就写进库。"""

    def __init__(self, store):
        super().__init__(daemon=True, name='poller')
        self.store = store
        self.cid = uuid.uuid4().hex
        self.seq = 0
        # connected：None 表示第一次长轮询还没返回（连接中），False 表示出错断开
        self.status = {'connected': None, 'mode': None, 'last_ok': None, 'last_msg': None, 'error': None}

    def run(self):
        delay = 3
        while True:
            try:
                self.poll_once()
                delay = 3
            except Exception as e:  # 网络断了、服务器出错都在这里，退避重连
                self.status.update(connected=False, error=f'{type(e).__name__}: {e}'[:200])
                log.warning('推送连接出错，%s 秒后重连：%s', delay, self.status['error'])
                time.sleep(delay)
                delay = min(delay * 2, 120)

    def poll_once(self):
        st = self.store
        pos = int(st.kv('mb_new', '-1'))
        key = st.kv('shared_key') if st.kv('key_state') != 'invalid' else None
        self.seq += 1
        body = urllib.parse.urlencode({'/new': pos, '__seq': self.seq}).encode()
        headers = {
            'User-Agent': UA,
            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
            'X-SILENCE-LOGGER': 'true',
            'Dont-Chunk': 'true',
            'Origin': 'https://linux.do',
            'Referer': 'https://linux.do/',
        }
        if key:
            headers['X-Shared-Session-Key'] = key
        req = urllib.request.Request(MB_URL.format(cid=self.cid), data=body, headers=headers, method='POST')
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=90) as resp:
            logged_out = resp.headers.get('Discourse-Logged-Out')
            raw = resp.read()
        msgs = json.loads(raw or b'[]')
        if key and logged_out:
            st.set_kv('key_state', 'invalid')
            log.info('登录 key 失效，先用匿名身份，等扩展送来新的')
        self.status.update(connected=True, mode='login' if key and not logged_out else 'anon',
                           last_ok=time.time(), error=None)
        added = 0
        for m in msgs if isinstance(msgs, list) else []:
            ch = m.get('channel')
            if ch == '/__status':
                new_pos = (m.get('data') or {}).get('/new')
                if new_pos is not None:
                    st.set_kv('mb_new', new_pos)
            elif ch == '/new':
                d = m.get('data') or {}
                if d.get('message_type') == 'new_topic' and d.get('topic_id'):
                    if st.add_push(d['topic_id'], d.get('payload') or {}):
                        added += 1
                st.set_kv('mb_new', m.get('message_id', pos))
        if added:
            self.status['last_msg'] = time.time()
            log.info('收到 %s 个新帖', added)
        if not msgs and time.time() - t0 < 1:
            time.sleep(3)  # 服务器没挂住连接就立刻返回了，别打太快


class App:
    def __init__(self, store, poller):
        self.store = store
        self.poller = poller
        self.ext = {'last_seen': None, 'ok': None, 'cf': False, 'error': None, 'logged_in': None, 'via': None}

    def state(self):
        st = self.store
        now = time.time()
        ext_alive = bool(self.ext['last_seen'] and now - self.ext['last_seen'] < EXT_STALE)
        key_state = 'none' if not st.kv('shared_key') else (st.kv('key_state') or 'ok')
        return {
            'rev': st.rev,
            'now': now,
            'push': dict(self.poller.status, key=key_state),
            'ext': dict(self.ext, alive=ext_alive),
            'pending': st.pending_counts(),
            'ui_theme': st.kv('ui_theme'),
        }


def make_handler(app):
    store = app.store
    allowed_hosts = {f'127.0.0.1:{PORT}', f'localhost:{PORT}'}
    mime = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
            '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8',
            '.svg': 'image/svg+xml', '.png': 'image/png', '.ico': 'image/x-icon'}

    class Handler(BaseHTTPRequestHandler):
        server_version = 'LDArchiver/1.0'
        protocol_version = 'HTTP/1.1'

        def log_message(self, fmt, *args):
            pass

        def _send(self, code, body=b'', ctype='application/json; charset=utf-8'):
            if isinstance(body, (dict, list)):
                body = json.dumps(body, ensure_ascii=False).encode()
            elif isinstance(body, str):
                body = body.encode()
            self.send_response(code)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

        def _send_file(self, f, ctype, download_name=None):
            """发本地存下的文件：支持 Range（视频拖动进度要用），附件带上原文件名。"""
            size = f.stat().st_size
            start, end = 0, size - 1
            rng = self.headers.get('Range', '')
            m = re.fullmatch(r'bytes=(\d*)-(\d*)', rng.strip()) if rng else None
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    start = int(m.group(1))
                    end = int(m.group(2)) if m.group(2) else size - 1
                else:
                    start = max(0, size - int(m.group(2)))
                end = min(end, size - 1)
                if start > end:
                    self.send_response(416)
                    self.send_header('Content-Range', f'bytes */{size}')
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                    return
                self.send_response(206)
                self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
            else:
                self.send_response(200)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(end - start + 1))
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Cache-Control', 'private, max-age=31536000, immutable')
            if download_name:
                self.send_header('Content-Disposition', "attachment; filename*=UTF-8''" + urllib.parse.quote(download_name))
            self.end_headers()
            with open(f, 'rb') as fh:
                fh.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = fh.read(min(262144, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)

        def _guard(self, api):
            # 只认本机地址，防 DNS 重绑定；接口要求自定义请求头，别的网页跨域调不进来
            if self.headers.get('Host') not in allowed_hosts:
                self._send(403, {'error': 'host'})
                return False
            if api and self.headers.get('X-LDA') != '1':
                self._send(403, {'error': 'header'})
                return False
            return True

        def _body(self):
            n = int(self.headers.get('Content-Length') or 0)
            if n > 8 * 1024 * 1024:
                raise ValueError('body too large')
            return json.loads(self.rfile.read(n) or b'{}') if n else {}

        def do_GET(self):
            path, _, qs = self.path.partition('?')
            q = urllib.parse.parse_qs(qs)
            if path.startswith('/api/'):
                if not self._guard(True):
                    return
                if path == '/api/state':
                    return self._send(200, app.state())
                if path == '/api/topics':
                    return self._send(200, store.list_topics())
                if path.startswith('/api/topic/'):
                    t = store.reader(int(path.rsplit('/', 1)[1]))
                    return self._send(200 if t else 404, t or {'error': 'not found'})
                if path == '/api/ext/work':
                    app.ext['last_seen'] = time.time()
                    return self._send(200, store.work())
                return self._send(404, {'error': 'not found'})
            if not self._guard(False):
                return
            if path.startswith('/media/'):
                f, ctype = store.media_file(urllib.parse.unquote(path[len('/media/'):]))
                if not f or not f.is_file():
                    return self._send(404, 'not found', 'text/plain; charset=utf-8')
                name = (q.get('name') or [None])[0]
                return self._send_file(f, ctype or mimetypes.guess_type(f.name)[0] or 'application/octet-stream', name)
            rel = urllib.parse.unquote(path.lstrip('/'))
            if rel == '' or rel.endswith('/'):
                rel += 'index.html'
            f = (STATIC / rel).resolve()
            if not f.is_relative_to(STATIC) or not f.is_file():
                return self._send(404, 'not found', 'text/plain; charset=utf-8')
            self._send(200, f.read_bytes(), mime.get(f.suffix, 'application/octet-stream'))

        def do_POST(self):
            path = self.path.partition('?')[0]
            if not self._guard(True):
                return
            try:
                b = self._body()
            except ValueError as e:
                return self._send(400, {'error': str(e)})
            if path == '/api/seen':
                store.set_seen(b.get('ids') or [], b.get('seen', True))
            elif path == '/api/clear':
                n = store.clear_batch(float(b.get('as_of') or time.time()))
                log.info('清空本批 %s 条', n)
                return self._send(200, {'cleared': n})
            elif path == '/api/ui':
                theme = b.get('theme')
                if theme not in THEMES:
                    return self._send(400, {'error': 'theme'})
                store.set_kv('ui_theme', theme)
            elif path == '/api/ext/session':
                key = (b.get('key') or '').strip()
                if key and len(key) < 200:
                    if key != store.kv('shared_key') or store.kv('key_state') == 'invalid':
                        log.info('收到登录 key（长度 %s）', len(key))
                    store.set_kv('shared_key', key)
                    store.set_kv('key_state', 'ok')
                    store.set_kv('key_at', time.time())
            elif path == '/api/ext/prefs':
                store.set_prefs({k: b.get(k) for k in ('muted_category_ids', 'indirectly_muted_category_ids',
                                                       'muted_tag_ids', 'username', 'logged_in')})
                app.ext['logged_in'] = b.get('logged_in')
            elif path == '/api/ext/categories':
                store.set_categories(b.get('categories') or [])
            elif path == '/api/ext/details':
                n = store.apply_details(b.get('requested'), b.get('topics'), b.get('users'))
                if n:
                    log.info('补上 %s 个帖子的标题', n)
            elif path == '/api/ext/content':
                store.apply_content(int(b['id']), bool(b.get('ok')), b.get('cooked'), b.get('raw'), b.get('status'))
            elif path == '/api/ext/resolved':
                store.apply_resolved(b.get('map') or {})
            elif path == '/api/ext/status':
                app.ext.update(last_seen=time.time(), ok=b.get('ok'), cf=bool(b.get('cf')),
                               error=b.get('error'), via=b.get('via'))
            else:
                return self._send(404, {'error': 'not found'})
            self._send(200, {'ok': True})

    return Handler


class Server(ThreadingHTTPServer):
    # Windows 上 SO_REUSEADDR 会让两个进程同时占一个端口，改用独占绑定，重复启动会直接失败
    allow_reuse_address = False
    daemon_threads = True

    def server_bind(self):
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def setup_logging():
    DATA.mkdir(parents=True, exist_ok=True)
    fmt = logging.Formatter('%(asctime)s %(levelname)s %(message)s')
    fh = RotatingFileHandler(DATA / 'ldarchiver.log', maxBytes=1_000_000, backupCount=3, encoding='utf-8')
    fh.setFormatter(fmt)
    log.addHandler(fh)
    if sys.stderr is not None:  # pythonw 下没有控制台
        sh = logging.StreamHandler()
        sh.setFormatter(fmt)
        log.addHandler(sh)
    log.setLevel(logging.INFO)


class AlreadyRunning(Exception):
    """端口已被占用，多半是已经有一个在运行。"""


class Running:
    def __init__(self, server, store, app):
        self.server, self.store, self.app = server, store, app

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        try:
            (DATA / 'ldarchiver.pid').unlink()
        except OSError:
            pass
        log.info('已退出')


def start_background():
    """在后台线程里启动推送监听和本地服务，返回 Running；已在运行时抛 AlreadyRunning。"""
    try:
        # 先占端口再开数据库：重复启动时直接失败，不去碰正在用的数据库
        server = Server((HOST, PORT), BaseHTTPRequestHandler)
    except OSError as e:
        raise AlreadyRunning(str(e)) from e
    store = Store(DATA / 'archive.db')
    poller = Poller(store)
    app = App(store, poller)
    server.RequestHandlerClass = make_handler(app)
    (DATA / 'ldarchiver.pid').write_text(str(os.getpid()))

    def housekeeping():
        while True:
            time.sleep(3600)
            try:
                store.housekeeping()
            except Exception:
                log.exception('清理出错')

    downloader = media.Downloader(store, store.media_dir)
    store.on_media = downloader.wake.set
    poller.start()
    downloader.start()
    threading.Thread(target=housekeeping, daemon=True, name='housekeeping').start()
    threading.Thread(target=server.serve_forever, daemon=True, name='http').start()
    log.info('已启动：http://%s:%s/（数据在 %s）', HOST, PORT, DATA)
    return Running(server, store, app)


def main():
    setup_logging()
    try:
        running = start_background()
    except AlreadyRunning as e:
        log.error('端口 %s 被占用，可能已经在运行：%s', PORT, e)
        sys.exit(1)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
    finally:
        running.stop()


if __name__ == '__main__':
    main()
