# -*- coding: utf-8 -*-
"""LINUX DO 新帖存档：托盘程序（打包成 exe 的入口）

- 在后台启动存档程序（推送监听 + 本地页面），系统托盘里放一个图标
- 单击图标打开查看页面；右键菜单可开关开机自启、打开数据文件夹、退出
- 重复启动时不再开第二份，只打开查看页面
- 参数 --background：开机自启时用，不自动打开页面
"""
import os
import sys
import threading
import time
import webbrowser
import winreg
from pathlib import Path

import pystray
from PIL import Image, ImageDraw

import ldarchiver as la

APP_TITLE = '新帖存档'
URL = f'http://127.0.0.1:{la.PORT}/'
RUN_KEY = r'Software\Microsoft\Windows\CurrentVersion\Run'
RUN_NAME = 'LinuxDoArchiver'


def make_icon(size=64):
    """画图标：青金底色上三条白线（列表），右上角一个琥珀色圆点（新帖）。先画大图再缩小，边缘更平滑。"""
    s = 256
    img = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 8, s - 8, s - 8), radius=56, fill=(44, 79, 142, 255))
    for i, w in enumerate((150, 150, 100)):
        y = 82 + i * 46
        d.rounded_rectangle((52, y, 52 + w, y + 22), radius=11, fill=(247, 245, 238, 255))
    d.ellipse((168, 30, 226, 88), fill=(226, 166, 91, 255))
    return img.resize((size, size), Image.LANCZOS)


# ---------- 开机自启：写在当前用户的启动项里，不需要管理员权限 ----------
def autostart_command():
    if getattr(sys, 'frozen', False):
        return f'"{sys.executable}" --background'
    pythonw = Path(sys.executable).with_name('pythonw.exe')
    return f'"{pythonw}" "{Path(__file__).resolve()}" --background'


def autostart_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            value, _ = winreg.QueryValueEx(k, RUN_NAME)
            return value == autostart_command()
    except OSError:
        return False


def set_autostart(on):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, autostart_command())
        else:
            try:
                winreg.DeleteValue(k, RUN_NAME)
            except FileNotFoundError:
                pass
    la.log.info('开机自启：%s', '开' if on else '关')


# ---------- 托盘 ----------
def tooltip(running):
    push = running.app.poller.status
    n = running.store.batch_count()
    text = f'{APP_TITLE} · 本批 {n} 条'
    if push.get('connected') is False:
        text += ' · 推送断开'
    return text


def main():
    background = '--background' in sys.argv
    la.setup_logging()
    try:
        running = la.start_background()
    except la.AlreadyRunning:
        la.log.info('已经在运行，只打开查看页面')
        if not background:
            webbrowser.open(URL)
        return

    def open_page(icon=None, item=None):
        webbrowser.open(URL)

    def toggle_autostart(icon, item):
        set_autostart(not autostart_enabled())

    def open_data(icon, item):
        os.startfile(la.DATA)

    def quit_app(icon, item):
        icon.stop()

    icon = pystray.Icon(RUN_NAME, make_icon(64), APP_TITLE, menu=pystray.Menu(
        pystray.MenuItem('打开新帖存档', open_page, default=True),
        pystray.MenuItem('开机自启', toggle_autostart, checked=lambda item: autostart_enabled()),
        pystray.MenuItem('打开数据文件夹', open_data),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem('退出', quit_app),
    ))

    def refresh():
        while True:
            try:
                icon.title = tooltip(running)
            except Exception:
                la.log.exception('更新托盘提示出错')
            time.sleep(20)

    def setup(icon):
        icon.visible = True
        threading.Thread(target=refresh, daemon=True, name='tray-refresh').start()
        if not background:
            open_page()

    try:
        icon.run(setup=setup)
    finally:
        running.stop()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        la.log.exception('托盘程序出错退出')
        raise
