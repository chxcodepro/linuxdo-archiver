#!/usr/bin/env bash
# 用无界面 Chrome 截查看页面的图（不开窗口、不抢焦点、不出声），配置目录放在 tests/ 下，截完删掉。
# 用页面自带的演示数据（?demo=1），只在页面里演示，不读也不改存档。
# 手机宽度：无界面 Chrome 的窗口最窄约 500px，改用 tests/m375.html 里 375px 宽的 iframe 截（右边灰色不是页面）。
# 用法：bash tests/shots.sh        默认截 18765 端口上正在运行的程序；别的端口：LDA_PORT=18766 bash tests/shots.sh
cd "$(dirname "$0")/.."
CHROME="/c/Program Files/Google/Chrome/Application/chrome.exe"
ROOT="$(pwd -W 2>/dev/null || pwd)"
OUT="$ROOT/tests/shots"
PROFILE="$ROOT/tests/.shots-profile"
BASE="http://127.0.0.1:${LDA_PORT:-18765}"
mkdir -p tests/shots
shot() {  # 文件名 宽,高 网址
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --no-first-run --no-default-browser-check \
    --mute-audio --user-data-dir="$PROFILE" --no-proxy-server --window-size="$2" --virtual-time-budget=8000 \
    --screenshot="$OUT/$1.png" "$3" >/dev/null 2>&1
}
phone() {  # 文件名 页面网址
  local u; u=$(python -c "import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=''))" "$2")
  shot "$1" 500,812 "file:///$ROOT/tests/m375.html#$u"
}
for t in night day; do
  shot  "$t-desktop" 1440,900 "$BASE/?demo=1&theme=$t&open=9900018"
  shot  "$t-empty"   1440,900 "$BASE/?demo=empty&theme=$t"
  phone "$t-phone-list" "$BASE/?demo=1&theme=$t"
done
rm -rf tests/.shots-profile
ls -1 tests/shots
