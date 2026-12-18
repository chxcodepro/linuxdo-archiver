# LINUX DO 新帖存档

linux.do 的新帖一发出来，就记到本机一份。浏览器开着、关着都在记。攒了一批，看完按住「清空本批」，下次重新攒。

## 组成

| 部分 | 位置 | 做什么 |
| --- | --- | --- |
| 程序 | `D:\project_resource\LinuxDoArchiver\LinuxDoArchiver.exe` | 托盘程序。一直挂着收 linux.do 的新帖推送（`ping.ldstatic.com`，没有 CF 盾），记下帖子 id、分区、标签和时间；在 <http://127.0.0.1:18765/> 提供查看页面 |
| 数据 | `D:\project_resource\LinuxDoArchiver\data` | `archive.db`（SQLite）、`media\`（帖子里的图片和附件）、`ldarchiver.log`（日志）。重新安装时保留 |
| 浏览器扩展 | `extension/` | 每 30 秒问程序要补哪些帖子，用你在 Chrome 里的登录状态去 linux.do 取标题和首帖正文，查出附件短链接对应的真实地址；把页面里的登录 key 交给程序，让它用你的身份收推送 |
| 源码 | `server/` | `ldarchiver.py`（推送监听、存储、接口，只用标准库）、`media.py`（从正文里找出图片和附件，下载到本机）、`tray.py`（托盘，exe 的入口）、`static/`（查看页面） |

推送里只有帖子 id，没有标题；linux.do 主站有 CF 盾，普通程序直接请求会被拦。所以标题和正文由扩展借你的浏览器去取，不需要过盾工具。

## 安装

**用安装程序（在别的电脑上装，或想在「设置 → 应用」里能卸载）**：在 [Releases](https://github.com/chxcodepro/linuxdo-archiver/releases) 下载 `LinuxDoArchiver-Setup-日期.exe` 运行（自己打包的在 `dist` 里）。

- 不需要管理员权限，装在当前用户名下。
- 默认装到 `D:\project_resource\LinuxDoArchiver`；电脑没有 D 盘时，装到 `%LOCALAPPDATA%\Programs\LinuxDoArchiver`。安装时可以改目录。
- 「开机自动在后台运行」默认勾上，桌面快捷方式默认不勾；开始菜单里会有「新帖存档」。
- 浏览器扩展一起装在安装目录的 `extension` 文件夹里，装完照下面第 2 步在 Chrome 里加载。
- 升级：直接运行新的安装程序。它会先关掉正在运行的程序，换掉程序文件，`data` 文件夹原样保留。
- 卸载：先关掉正在运行的程序，再删掉程序文件、快捷方式，以及指向这个目录的开机自启项。`data` 文件夹（存档、图片、附件、日志）保留，不需要了再手动删。
- 安装程序没有代码签名，在别的电脑上第一次运行时，Windows 可能提示「Windows 已保护你的电脑」，点「更多信息 → 仍要运行」。

**不用安装程序**：`dist\LinuxDoArchiver` 文件夹本身就是绿色版，拷到哪里都能直接运行。

1. **启动程序**：双击 `D:\project_resource\LinuxDoArchiver\LinuxDoArchiver.exe`。托盘里出现图标（可能在任务栏右下角的「^」里），同时打开查看页面。再双击一次 exe 不会开第二份，只会打开查看页面。
2. **装扩展**：Chrome 地址栏打开 `chrome://extensions`，打开右上角「开发者模式」，点「加载已解压的扩展程序」，选 `D:\project\Linuxdo-clone\extension` 文件夹（用安装程序装的，选安装目录下的 `extension`）。以后扩展有更新，在同一页面点它的「重新加载」（刷新图标）。
3. **打开一次 linux.do**（保持登录）：查看页面右上角变成「推送 · 登录」「补全正常」就好了。
4. **关窗后继续补**：扩展申请了 `background` 权限，Chrome 关掉所有窗口后会留在托盘里继续运行，开机登录后也会自动在后台启动。要确认 Chrome「设置 → 系统 → 关闭 Google Chrome 后继续运行后台应用」是打开的。
5. **开机自启**：右键托盘图标，勾上「开机自启」（写在当前用户的启动项里，不需要管理员权限）。

## 托盘图标

- **单击**：打开查看页面（在默认浏览器里）。
- **右键菜单**：打开新帖存档、开机自启（勾选）、打开数据文件夹、退出。
- **鼠标停在图标上**：显示本批有多少条；推送断开时也会提示。

## 查看页面

左右两栏：左边是一块出发信息屏，列出本批帖子（上次清空之后收到的，新的在上）；右边是阅读区。

- **点一行**：右边显示首帖全文，包括链接、图片和附件。标题下面一行是作者、时间、分区、标签和「原帖」链接。点开过的帖子变灰、状态写「已读」，仍然留在列表里。
- **图片和附件存在本机**：程序收到正文后，自动把里面的图片和附件下载到 `data\media`，阅读区用的就是本机这份，原帖被删、被改也还能看、能下载。附件列在正文上面，存好了显示「已存本地」和大小，点「下载」用原文件名保存。单张图片超过 30 MB、单个附件超过 200 MB 不存，只给原链接。点正文里的图片看大图，Esc 或点一下关闭。
- **分区**：单击一个分区只看这一类，再单击它回到全部；按住 Ctrl 或 Shift 单击可以多选。鼠标移到分区那一排，后面会出现「全选」「全不选」。
- **搜索**：搜标题、作者、分区、标签和正文开头。按 `/` 直接跳到搜索框。
- **键盘**：`J`、`K` 或上下方向键换上一条、下一条。
- **日屏、夜屏**：鼠标移到左上角，批号右边出现切换图标，在「自动」（7 点到 19 点用日屏）、日屏、夜屏之间轮换。
- **按住清空本批**：按住约 1 秒，整批帖子连同本机存的图片附件一起删掉，下次重新攒（别的批还用到的文件会留下）。按住期间新到的帖子留到下一批。
- **状态灯**：左上角两盏灯，一盏是推送（「推送 · 登录」或「推送 · 匿名」），一盏是补全（「补全正常」或还剩几条要补）。每一行右边写着这条的状态：补全中、补正文、可读、正在看、已读、没取到。
- **手机宽度**：列表和阅读页分开，点一行进阅读页，左上角箭头或手机的返回键回到列表。

在 linux.do 网站上屏蔽的分区和标签，这里也不收。

## 细节

- **登录身份**：扩展从 linux.do 页面读出 `shared_session_key`，交给本机程序，程序只把它发给 `ping.ldstatic.com`。页面和日志里都不显示这个 key（日志只记长度）。带上它能收到需要等级的分区，实测比匿名多出约三分之一的帖子。没有它时用匿名身份，页面上显示「推送 · 匿名」。
- **断线回补**：推送服务器只保留最近约 150 条消息（实测约 1 小时）。程序断开再连上时，跳过的帖子 id 会逐个交给扩展去确认，最多回补最近 3000 个。
- **CF 盾**：扩展先在后台直接请求；被 CF 拦下时，借一个已打开的 linux.do 页面代发；没有打开的页面时，最多每 15 分钟开一个最小化的 linux.do 窗口过一下验证，1 分钟后自动关掉。如果验证需要手动点，页面上会显示「需要打开一次 linux.do」。
- **请求频率**：平时每个新帖只多 1～2 个请求；回补时每 30 秒最多 5 个请求。图片和附件由程序直接从 linux.do 的图片服务器（`cdn.ldstatic.com`、`cdn3.ldstatic.com`，没有 CF 盾）下载，每次一个，失败的隔 2 分钟重试，最多 3 次。请求 JSON 接口不会把帖子标成已读，也不增加浏览量（另外加了 `Discourse-Track-View: false`）。
- **端口**：默认 18765。要改的话，设环境变量 `LDA_PORT`，同时改 `extension/manifest.json` 和 `extension/background.js` 里的地址。数据目录可以用环境变量 `LDA_DATA` 指定。

## 重新打包

改了源码后，在项目目录运行：

```bash
powershell -ExecutionPolicy Bypass -File scripts/build.ps1
```

它会在 `.venv-build` 里装好固定版本的 PyInstaller 6.22.3、pystray 0.19.5、Pillow 13.0.0，打包到 `dist/LinuxDoArchiver`（目录版，不是单文件：单文件每次启动都要解压到 C 盘临时目录），再装到 `D:\project_resource\LinuxDoArchiver`：先关掉正在运行的程序，替换程序文件，`data` 文件夹原样保留。PyInstaller 的缓存放在 `build/`，不写 C 盘。

- `-NoInstall`：只打包不安装。
- `-SkipBuild`：不重新打包，只安装 `dist` 里现有的。
- `-Target 目录`：装到别的目录。
- `-Setup`：另外生成安装程序 `dist\LinuxDoArchiver-Setup-日期.exe`（版本号就是编译当天的日期）。脚本是 `installer/LinuxDoArchiver.iss`，用 Inno Setup 7.1.1 编译。Inno Setup 是从官方 GitHub 发布页下载的，用它自带的便携模式装在 `D:\project_resource\InnoSetup`，没写卸载项和快捷方式。只生成安装程序、不装到本机：`-SkipBuild -Setup -NoInstall`。

装完要重新启动程序（双击 exe）。

不打包直接从源码运行：`python server/tray.py`（数据在项目的 `data/`）。

## 测试

```bash
python -m unittest discover -s tests
```

- `tests/feed_sample.py`：模拟扩展，把一份真实数据交给正在运行的程序，用来看页面效果。
- `tests/shots.sh`：用无界面 Chrome 截日屏、夜屏在电脑和手机宽度下的图，放在 `tests/shots/`。截图用页面自带的演示数据（网址加 `?demo=1`，只在页面里演示，不会动你的存档）。演示数据 `server/static/preview/topics.json` 和 `tests/sample_ext_data.json` 里的帖子、用户名都是编的，不要换成真实帖子。
