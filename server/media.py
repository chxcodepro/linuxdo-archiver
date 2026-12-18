# -*- coding: utf-8 -*-
"""正文里的图片、原图、附件、视频：抽出来、下载到本地、显示时换成本地地址。

- 图片和附件实际放在 cdn.ldstatic.com / cdn3.ldstatic.com，没有 CF 盾，程序直接下载
- 附件在正文里是 linux.do/uploads/short-url/... 短链（有 CF 盾），由扩展用浏览器解析出 CDN 地址后再下载
- 文件按网址的 sha1 命名，放在 data/media/ 下；同一个网址只下载一次
"""
import hashlib
import html
import logging
import mimetypes
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

log = logging.getLogger('ldarchiver')

LD = 'https://linux.do'
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
IMAGE_KINDS = {'image', 'image_full', 'emoji', 'avatar'}
MAX_IMAGE = 30 * 1024 * 1024    # 单张图片上限
MAX_FILE = 200 * 1024 * 1024    # 单个附件、视频上限，超过的只留原链接
TRIES = 3
RETRY_GAP = 120


def normalize(url):
    """把正文里的地址变成完整网址；不是 http(s) 的（锚点、mailto、data:）返回 None。"""
    url = (url or '').strip()
    if url.startswith('//'):
        url = 'https:' + url
    elif url.startswith('/'):
        url = LD + url
    if not url.startswith(('http://', 'https://')):
        return None
    return url


def needs_resolve(url):
    """linux.do 主站上的上传文件（附件短链）有 CF 盾，要扩展先解析出 CDN 地址。"""
    return url.startswith(LD + '/uploads/')


class _Collector(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items = []       # (网址, 种类, 名字)
        self._att = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = (a.get('class') or '').split()
        if tag == 'img' and a.get('src'):
            kind = 'avatar' if 'avatar' in cls else 'emoji' if 'emoji' in cls else 'image'
            self.items.append((a['src'], kind, a.get('alt') or ''))
        elif tag == 'a' and a.get('href'):
            if 'lightbox' in cls:
                self.items.append((a['href'], 'image_full', a.get('title') or ''))
            elif 'attachment' in cls:
                self._att = [a['href'], '']
        elif tag in ('video', 'audio', 'source') and a.get('src'):
            self.items.append((a['src'], 'video', ''))
        if a.get('data-video-src'):
            self.items.append((a['data-video-src'], 'video', ''))

    def handle_data(self, data):
        if self._att is not None:
            self._att[1] += data

    def handle_endtag(self, tag):
        if tag == 'a' and self._att is not None:
            self.items.append((self._att[0], 'attachment', self._att[1].strip()))
            self._att = None


def extract(cooked):
    """从正文 HTML 里找出要存到本地的文件，返回 [(完整网址, 种类, 名字)]，同一网址同一种类只留一个。"""
    p = _Collector()
    try:
        p.feed(cooked or '')
        p.close()
    except Exception:
        log.exception('解析正文出错')
    seen, out = set(), []
    for url, kind, name in p.items:
        n = normalize(url)
        if n and (n, kind) not in seen:
            seen.add((n, kind))
            out.append((n, kind, name))
    return out


_ATTR = re.compile(r'(\s(?:src|href|data-video-src|poster)=")([^"]*)(")')
_SRCSET = re.compile(r'\ssrcset="[^"]*"')
_VIDEO = re.compile(r'<div class="video-placeholder-container"[^>]*?data-video-src="([^"]*)"[^>]*>')


def render(cooked, local):
    """显示用：站内相对地址补全成 linux.do 网址；已经下载的文件换成本地地址。local: {完整网址: 本地地址}"""
    def sub(m):
        n = normalize(html.unescape(m.group(2)))
        if n is None:
            return m.group(0)
        return m.group(1) + html.escape(local.get(n) or n, quote=True) + m.group(3)

    out = _ATTR.sub(sub, cooked or '')
    out = _SRCSET.sub('', out)  # 去掉多尺寸，浏览器只用 src（本地那份）
    # 视频在原站要靠脚本把占位换成播放器，这里直接换成 <video>，占位里的东西藏起来
    out = _VIDEO.sub(lambda m: f'<video controls preload="metadata" src="{m.group(1)}"></video><div hidden>', out)
    return out


def file_name(url, mime=None):
    """本地文件名：网址的 sha1 + 扩展名，分到 256 个子目录里。"""
    h = hashlib.sha1(url.encode()).hexdigest()
    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()
    if not re.fullmatch(r'\.[a-z0-9]{1,6}', ext or ''):
        ext = (mimetypes.guess_extension((mime or '').split(';')[0].strip()) or '') if mime else ''
    return f'{h[:2]}/{h}{ext}'


class Downloader(threading.Thread):
    """一个线程按顺序下载。store 提供 next_media() 和 media_result()。"""

    def __init__(self, store, media_dir):
        super().__init__(daemon=True, name='downloader')
        self.store = store
        self.dir = Path(media_dir)
        self.wake = threading.Event()

    def run(self):
        while True:
            try:
                job = self.store.next_media()
            except Exception:
                log.exception('取下载任务出错')
                job = None
            if not job:
                self.wake.wait(30)
                self.wake.clear()
                continue
            self.fetch(job)

    def fetch(self, job):
        url = job['url']
        src = job['final_url'] or url
        limit = MAX_IMAGE if job['kind'] in IMAGE_KINDS else MAX_FILE
        req = urllib.request.Request(src, headers={'User-Agent': UA, 'Referer': LD + '/'})
        tmp = None
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                mime = r.headers.get('Content-Type')
                length = int(r.headers.get('Content-Length') or 0)
                if length > limit:
                    self.store.media_result(url, 'skipped', size=length, mime=mime)
                    log.info('文件太大没下载（%.1f MB）：%s', length / 1048576, src)
                    return
                rel = file_name(src, mime)
                dest = self.dir / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_name(dest.name + '.part')
                total = 0
                with open(tmp, 'wb') as f:
                    while True:
                        chunk = r.read(65536)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > limit:
                            break
                        f.write(chunk)
                if total > limit:
                    tmp.unlink(missing_ok=True)
                    self.store.media_result(url, 'skipped', size=total, mime=mime)
                    return
                os.replace(tmp, dest)
                self.store.media_result(url, 'done', path=rel, size=total, mime=mime)
        except urllib.error.HTTPError as e:
            if tmp:
                tmp.unlink(missing_ok=True)
            # 403/404/410：文件没了或没权限，不再重试；其他错误稍后重试
            self.store.media_result(url, 'failed' if e.code in (403, 404, 410) else 'retry')
            log.info('下载失败 HTTP %s：%s', e.code, src)
        except Exception as e:
            if tmp:
                tmp.unlink(missing_ok=True)
            self.store.media_result(url, 'retry')
            log.info('下载出错 %s：%s', type(e).__name__, src)
        time.sleep(0.2)


def make_excerpt(raw, limit=120):
    """列表里显示的摘要：去掉 Markdown 记号，压成一行。"""
    t = raw or ''
    t = re.sub(r'```.*?```', ' ', t, flags=re.S)
    t = re.sub(r'!\[[^\]]*\]\([^)]*\)', ' ', t)
    t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r'\[/?[a-z]+[^\]]*\]', ' ', t)
    t = re.sub(r'(^|\s)[#>*\-+|`]+', ' ', t)
    t = re.sub(r'\*{1,3}|~~|`', '', t)  # 句中的加粗、斜体、删除线、行内代码记号
    t = re.sub(r'https?://\S+', ' ', t)
    t = re.sub(r':[a-z0-9_+\-]+:', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t[:limit]
