# -*- coding: utf-8 -*-
"""存储和本地存图的单元测试（不连外网）。用法：python -m unittest discover -s tests"""
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'server'))
import ldarchiver as la  # noqa: E402
import media  # noqa: E402


def topic(tid, cat=4, title=None):
    return {'id': tid, 'title': title or f'帖子 {tid}', 'slug': 'topic', 'category_id': cat,
            'tags': [{'id': 1, 'name': '标签'}], 'posters': [{'description': '原始发帖人', 'user_id': 9}],
            'posts_count': 1, 'reply_count': 0, 'like_count': 0, 'views': 1, 'created_at': '2026-12-15T11:00:00Z'}


COOKED = (
    '<p>看图 <img src="https://cdn.ldstatic.com/images/emoji/twemoji/smiley.png?v=16&amp;x=1" class="emoji" alt=":smiley:"></p>'
    '<div class="lightbox-wrapper"><a class="lightbox" href="https://cdn3.ldstatic.com/original/4X/a/b/c/full.jpeg" title="截图">'
    '<img src="https://cdn3.ldstatic.com/optimized/4X/a/b/c/full_2_454x500.jpeg" srcset="https://cdn3.ldstatic.com/x_1.jpeg, '
    'https://cdn3.ldstatic.com/x_2.jpeg 2x" width="454" height="500"></a></div>'
    '<p><a class="attachment" href="/uploads/short-url/abc.zip">工具.zip</a> (160.4 KB)</p>'
    '<div class="video-placeholder-container" data-video-src="/uploads/short-url/vid.mp4"></div>'
    '<p><a href="/t/topic/123">站内帖子</a> <a href="https://example.com/page">外部链接</a> <a href="#x">锚点</a></p>'
)


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.s = la.Store(Path(self.tmp.name) / 't.db')

    def tearDown(self):
        self.s.db.close()
        self.tmp.cleanup()

    def ids(self):
        return [t['id'] for t in self.s.list_topics()['topics']]

    def test_push_then_details(self):
        self.s.add_push(100, {'category_id': 4, 'tags': [{'id': 1}], 'created_at': 'x'})
        self.assertEqual(self.s.work()['detail_ids'], [100])
        self.s.apply_details([100], [topic(100)], [{'id': 9, 'username': 'alice'}])
        t = self.s.topic(100)
        self.assertEqual((t['state'], t['title'], t['author']), ('ok', '帖子 100', 'alice'))
        self.assertEqual(self.s.work()['content_ids'], [100])
        self.s.apply_content(100, True, '<p>正文</p>', '## 标题\n正文 **加粗** [链接](https://a.b)')
        self.assertEqual(self.s.work()['content_ids'], [])
        self.assertEqual(self.s.topic(100)['excerpt'], '标题 正文 加粗 链接')

    def test_missing_after_retries(self):
        self.s.add_push(100, {'category_id': 4})
        for _ in range(la.DETAIL_TRIES):
            self.s.apply_details([100], [], [])
        self.assertEqual(self.s.topic(100)['state'], 'missing')
        self.assertEqual(self.ids(), [100])  # 没取到标题也留着

    def test_gaps_and_cap(self):
        self.s.add_push(100, {'category_id': 4})
        self.s.add_push(105, {'category_id': 4})
        gaps = [r['id'] for r in self.s.db.execute('SELECT id FROM gaps ORDER BY id')]
        self.assertEqual(gaps, [101, 102, 103, 104])
        self.s.apply_details([101, 102], [topic(101)], [])
        self.assertIn(101, self.ids())
        self.s.apply_details([102], [], [])
        self.assertIsNone(self.s.db.execute('SELECT 1 FROM gaps WHERE id=102').fetchone())
        self.s.add_push(105 + la.GAP_CAP + 500, {'category_id': 4})
        n = self.s.db.execute('SELECT COUNT(*) FROM gaps WHERE id>105').fetchone()[0]
        self.assertEqual(n, la.GAP_CAP)

    def test_late_push_fills_gap(self):
        self.s.add_push(100, {'category_id': 4})
        self.s.add_push(103, {'category_id': 4})
        self.s.add_push(101, {'category_id': 4})
        self.assertIsNone(self.s.db.execute('SELECT 1 FROM gaps WHERE id=101').fetchone())
        self.assertEqual(self.ids(), [103, 101, 100])

    def test_muted(self):
        self.s.set_prefs({'muted_category_ids': [11], 'indirectly_muted_category_ids': [35], 'muted_tag_ids': [7]})
        self.assertFalse(self.s.add_push(1, {'category_id': 11}))
        self.assertFalse(self.s.add_push(2, {'category_id': 35}))
        self.assertFalse(self.s.add_push(3, {'category_id': 4, 'tags': [{'id': 7}]}))
        self.assertTrue(self.s.add_push(4, {'category_id': 4, 'tags': [{'id': 8}]}))
        self.s.add_push(5, {'category_id': 20})
        self.s.set_prefs({'muted_category_ids': [11, 20]})
        self.assertEqual(self.ids(), [4])

    def test_clear_batch(self):
        for i in (100, 101, 102):
            self.s.add_push(i, {'category_id': 4})
        as_of = time.time()
        time.sleep(0.01)
        self.s.add_push(103, {'category_id': 4})  # 清空前一刻才到的，留给下一批
        self.assertEqual(self.s.clear_batch(as_of), 3)
        self.assertEqual(self.ids(), [103])
        self.assertFalse(self.s.add_push(100, {'category_id': 4}))
        self.s.apply_details([102], [topic(102)], [])
        self.assertNotIn(102, self.ids())

    def test_content_gone(self):
        self.s.add_push(100, {'category_id': 4})
        self.s.apply_details([100], [topic(100)], [])
        self.s.apply_content(100, False, status=404)
        self.assertEqual(self.s.work()['content_ids'], [])
        self.assertEqual(self.s.topic(100)['content_gone'], 1)

    # ---- 图片、附件存本地 ----
    def media_rows(self):
        return {r['url']: dict(r) for r in self.s.db.execute('SELECT * FROM media')}

    def test_media_index_resolve_render(self):
        self.s.add_push(100, {'category_id': 4})
        self.s.apply_details([100], [topic(100)], [])
        self.s.apply_content(100, True, COOKED, '正文')
        rows = self.media_rows()
        short = 'https://linux.do/uploads/short-url/abc.zip'
        self.assertEqual(rows[short]['state'], 'resolve')            # 附件短链等扩展解析
        self.assertEqual(rows['https://cdn3.ldstatic.com/original/4X/a/b/c/full.jpeg']['state'], 'pending')
        self.assertIn('https://cdn.ldstatic.com/images/emoji/twemoji/smiley.png?v=16&x=1', rows)  # &amp; 还原
        self.assertNotIn('https://linux.do/t/topic/123', rows)        # 普通链接不下载
        self.assertEqual(self.s.work()['resolve_urls'], [r for r in self.s.work()['resolve_urls']])
        self.assertEqual(set(self.s.work()['resolve_urls']), {short, 'https://linux.do/uploads/short-url/vid.mp4'})

        self.s.apply_resolved({short: 'https://cdn3.ldstatic.com/original/4X/z/tool.zip',
                               'https://linux.do/uploads/short-url/vid.mp4': None})
        rows = self.media_rows()
        self.assertEqual((rows[short]['state'], rows[short]['final_url']), ('pending', 'https://cdn3.ldstatic.com/original/4X/z/tool.zip'))
        self.assertEqual(rows['https://linux.do/uploads/short-url/vid.mp4']['tries'], 1)

        # 下载完成后，正文里换成本地地址；没下载的补全成完整网址
        self.s.media_result(short, 'done', path='ab/tool.zip', size=164228, mime='application/zip')
        self.s.media_result('https://cdn3.ldstatic.com/optimized/4X/a/b/c/full_2_454x500.jpeg', 'done', path='cd/img.jpeg', size=10)
        r = self.s.reader(100)
        self.assertIn('src="/media/cd/img.jpeg"', r['html'])
        self.assertNotIn('srcset', r['html'])
        self.assertIn('href="/media/ab/tool.zip?name=%E5%B7%A5%E5%85%B7.zip"', r['html'])
        self.assertIn('href="https://linux.do/t/topic/123"', r['html'])
        self.assertIn('href="https://example.com/page"', r['html'])
        self.assertIn('href="#x"', r['html'])
        self.assertIn('<video controls preload="metadata" src="https://linux.do/uploads/short-url/vid.mp4"></video>', r['html'])
        self.assertEqual(r['attachments'], [{'name': '工具.zip', 'url': '/media/ab/tool.zip?name=%E5%B7%A5%E5%85%B7.zip',
                                             'state': 'done', 'size': 164228}])
        self.assertEqual(self.s.media_file('ab/tool.zip')[0], self.s.media_dir / 'ab/tool.zip')
        self.assertEqual(self.s.media_file('../t.db'), (None, None))  # 只认登记过的文件
        listed = self.s.list_topics()['topics'][0]
        self.assertEqual((listed['images'], listed['files']), (1, 1))

    def test_clear_removes_files_but_keeps_shared(self):
        for tid in (100, 101):
            self.s.add_push(tid, {'category_id': 4})
            self.s.apply_details([tid], [topic(tid)], [])
        shared = '<img src="https://cdn.ldstatic.com/e.png" class="emoji">'
        self.s.apply_content(100, True, shared + '<img src="https://cdn3.ldstatic.com/only100.png">', '')
        as_of = time.time()
        time.sleep(0.01)
        self.s.db.execute('UPDATE topics SET received_at=? WHERE id=101', (as_of + 1,))
        self.s.apply_content(101, True, shared, '')
        for url, rel in (('https://cdn.ldstatic.com/e.png', 'e/e.png'), ('https://cdn3.ldstatic.com/only100.png', 'o/o.png')):
            f = self.s.media_dir / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b'x')
            self.s.media_result(url, 'done', path=rel, size=1)
        self.s.clear_batch(as_of)
        self.assertFalse((self.s.media_dir / 'o/o.png').exists())   # 只有被清掉的帖子用
        self.assertTrue((self.s.media_dir / 'e/e.png').exists())    # 另一个帖子还在用
        self.assertEqual(set(self.media_rows()), {'https://cdn.ldstatic.com/e.png'})


class _Files(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        body = {'/ok.png': b'\x89PNG' + b'0' * 100, '/big.zip': b'0' * 5000}.get(self.path)
        if body is None:
            self.send_response(404)
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        self.send_response(200)
        self.send_header('Content-Type', 'image/png' if self.path.endswith('png') else 'application/zip')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class DownloaderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.s = la.Store(Path(self.tmp.name) / 't.db')
        self.http = ThreadingHTTPServer(('127.0.0.1', 0), _Files)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.base = f'http://127.0.0.1:{self.http.server_port}'
        self.dl = media.Downloader(self.s, self.s.media_dir)

    def tearDown(self):
        self.http.shutdown()
        self.http.server_close()
        self.s.db.close()
        self.tmp.cleanup()

    def add(self, path, kind):
        self.s.db.execute("INSERT INTO media(url, kind, state, added_at) VALUES(?, ?, 'pending', ?)",
                          (self.base + path, kind, time.time()))
        return self.s.next_media()

    def state(self, path):
        return dict(self.s.db.execute('SELECT * FROM media WHERE url=?', (self.base + path,)).fetchone())

    def test_download_ok(self):
        self.dl.fetch(self.add('/ok.png', 'image'))
        r = self.state('/ok.png')
        self.assertEqual((r['state'], r['size']), ('done', 104))
        self.assertEqual((self.s.media_dir / r['path']).read_bytes()[:4], b'\x89PNG')
        self.assertTrue(r['path'].endswith('.png'))

    def test_too_big_skipped(self):
        old = media.MAX_FILE
        media.MAX_FILE = 1000
        try:
            self.dl.fetch(self.add('/big.zip', 'attachment'))
        finally:
            media.MAX_FILE = old
        r = self.state('/big.zip')
        self.assertEqual((r['state'], r['path']), ('skipped', None))
        self.assertEqual(list(self.s.media_dir.rglob('*')), [])

    def test_404_failed(self):
        self.dl.fetch(self.add('/nope.png', 'image'))
        self.assertEqual(self.state('/nope.png')['state'], 'failed')


if __name__ == '__main__':
    unittest.main()
