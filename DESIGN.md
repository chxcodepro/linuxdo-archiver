---
name: 新帖存档
description: 车站出发信息屏：本机 linux.do 新帖存档的扫读、阅读与按批清空界面
colors:
  night-board: "#0D0F12"
  night-panel: "#14171B"
  night-ink: "#ECE8DD"
  night-strong: "#FFFFFF"
  night-sub: "#8E8B84"
  night-dim: "#5F5D58"
  night-time: "#F5A623"
  night-sel: "#1E2228"
  night-hover: "#13161A"
  night-chip: "#1A1D22"
  night-chip-hi: "#23272E"
  night-on: "#ECE8DD"
  night-on-ink: "#0D0F12"
  night-field: "#13161A"
  night-line: "rgba(236, 232, 221, .11)"
  night-ok: "#3CC488"
  night-warn: "#F5A623"
  night-bad: "#F0666B"
  night-hold-fill: "rgba(245, 166, 35, .32)"
  night-code: "#0D0F12"
  night-code-ink: "#C7D3E3"
  night-file: "#0F1215"
  night-link: "#ECE8DD"
  night-scrim: "rgba(6, 7, 9, .94)"
  night-pick: "#F5A623"
  night-pick-ink: "#0D0F12"
  day-board: "#EDEFF2"
  day-panel: "#FBFBFC"
  day-ink: "#0B1F3A"
  day-strong: "#061429"
  day-sub: "#52607A"
  day-dim: "#949DAD"
  day-time: "#0B1F3A"
  day-sel: "#FFD84D"
  day-hover: "#E3E6EB"
  day-chip: "#DFE3E9"
  day-chip-hi: "#D2D8E0"
  day-on: "#0B1F3A"
  day-on-ink: "#FFFFFF"
  day-field: "#FFFFFF"
  day-line: "rgba(11, 31, 58, .12)"
  day-ok: "#0B6B47"
  day-warn: "#8A4D00"
  day-bad: "#C2312B"
  day-hold-fill: "#FFD84D"
  day-code: "#EDEFF2"
  day-code-ink: "#0B1F3A"
  day-file: "#EDEFF2"
  day-link: "#0B1F3A"
  day-scrim: "rgba(237, 239, 242, .97)"
  day-pick: "#0B1F3A"
  day-pick-ink: "#FFFFFF"
typography:
  display:
    fontFamily: "Noto Sans SC, Microsoft YaHei UI, PingFang SC, sans-serif"
    fontSize: "36px"
    fontWeight: 700
    lineHeight: 1.32
    letterSpacing: "-0.01em"
  headline:
    fontFamily: "Noto Sans SC, Microsoft YaHei UI, PingFang SC, sans-serif"
    fontSize: "26px"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "0.04em"
  departure-time:
    fontFamily: "Bahnschrift, DIN Alternate, DIN Next, Segoe UI, Noto Sans SC, Microsoft YaHei UI, sans-serif"
    fontSize: "19px"
    fontWeight: 600
    lineHeight: 1.3
    fontFeature: "tnum"
    fontVariation: "wdth 87.5"
  title:
    fontFamily: "Noto Sans SC, Microsoft YaHei UI, PingFang SC, sans-serif"
    fontSize: "15.5px"
    fontWeight: 500
    lineHeight: 1.5
  body:
    fontFamily: "Noto Sans SC, Microsoft YaHei UI, PingFang SC, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.6
  reading:
    fontFamily: "Noto Sans SC, Microsoft YaHei UI, PingFang SC, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.95
  reading-h1:
    fontFamily: "Noto Sans SC, Microsoft YaHei UI, PingFang SC, sans-serif"
    fontSize: "24px"
    fontWeight: 700
    lineHeight: 1.4
  reading-h2:
    fontFamily: "Noto Sans SC, Microsoft YaHei UI, PingFang SC, sans-serif"
    fontSize: "21px"
    fontWeight: 700
    lineHeight: 1.4
  reading-h3:
    fontFamily: "Noto Sans SC, Microsoft YaHei UI, PingFang SC, sans-serif"
    fontSize: "18px"
    fontWeight: 700
    lineHeight: 1.4
  control:
    fontFamily: "Noto Sans SC, Microsoft YaHei UI, PingFang SC, sans-serif"
    fontSize: "13.5px"
    fontWeight: 600
  label:
    fontFamily: "Noto Sans SC, Microsoft YaHei UI, PingFang SC, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1
  meta:
    fontFamily: "Noto Sans SC, Microsoft YaHei UI, PingFang SC, sans-serif"
    fontSize: "12.5px"
    fontWeight: 400
  column:
    fontFamily: "Noto Sans SC, Microsoft YaHei UI, PingFang SC, sans-serif"
    fontSize: "11.5px"
    fontWeight: 400
    letterSpacing: "0.18em"
  code:
    fontFamily: "Cascadia Mono, Consolas, monospace"
    fontSize: "13.5px"
    fontWeight: 400
    lineHeight: 1.65
rounded:
  sq: "2px"
  plat: "4px"
  sm: "6px"
  md: "8px"
  dot: "50%"
spacing:
  u1: "3px"
  u2: "6px"
  u3: "9px"
  u4: "12px"
  u5: "15px"
  u6: "18px"
  pad-narrow: "24px"
  u12: "36px"
  pad: "48px"
  u24: "72px"
  u32: "96px"
components:
  departure-row:
    textColor: "{colors.night-ink}"
    typography: "{typography.title}"
    padding: "13px 48px"
  departure-row-hover:
    backgroundColor: "{colors.night-hover}"
  departure-row-current:
    backgroundColor: "{colors.night-sel}"
    textColor: "{colors.night-strong}"
  departure-row-current-day:
    backgroundColor: "{colors.day-sel}"
    textColor: "{colors.day-ink}"
  departure-row-read:
    textColor: "{colors.night-sub}"
  departure-time:
    textColor: "{colors.night-time}"
    typography: "{typography.departure-time}"
    width: "62px"
  platform-chip:
    backgroundColor: "{colors.night-chip}"
    textColor: "{colors.night-ink}"
    typography: "{typography.label}"
    rounded: "{rounded.plat}"
    height: "32px"
    padding: "0 12px"
  platform-chip-off:
    textColor: "{colors.night-sub}"
    typography: "{typography.label}"
    rounded: "{rounded.plat}"
    height: "32px"
    padding: "0 12px"
  platform-chip-hover:
    backgroundColor: "{colors.night-chip-hi}"
    textColor: "{colors.night-ink}"
  platform-all-on:
    backgroundColor: "{colors.night-on}"
    textColor: "{colors.night-on-ink}"
    rounded: "{rounded.plat}"
    height: "32px"
    padding: "0 12px"
  hold-button:
    backgroundColor: "{colors.night-chip}"
    textColor: "{colors.night-ink}"
    typography: "{typography.control}"
    rounded: "7px"
    height: "38px"
    padding: "0 16px"
  hold-button-hover:
    backgroundColor: "{colors.night-chip-hi}"
  hold-button-fill:
    backgroundColor: "{colors.night-hold-fill}"
  hold-button-fill-day:
    backgroundColor: "{colors.day-hold-fill}"
  search-field:
    backgroundColor: "{colors.night-field}"
    textColor: "{colors.night-ink}"
    rounded: "{rounded.md}"
    height: "40px"
    padding: "0 14px"
  icon-button:
    textColor: "{colors.night-sub}"
    rounded: "{rounded.md}"
    size: "36px"
  icon-button-hover:
    backgroundColor: "{colors.night-chip}"
    textColor: "{colors.night-ink}"
  file-ticket:
    backgroundColor: "{colors.night-file}"
    textColor: "{colors.night-ink}"
    rounded: "{rounded.md}"
    padding: "14px 18px"
  file-download:
    textColor: "{colors.night-ink}"
    rounded: "{rounded.sm}"
    height: "32px"
    padding: "0 12px"
  file-download-hover:
    backgroundColor: "{colors.night-chip}"
  code-block:
    backgroundColor: "{colors.night-code}"
    textColor: "{colors.night-ink}"
    typography: "{typography.code}"
    rounded: "{rounded.md}"
    padding: "15px 18px"
  inline-code:
    backgroundColor: "{colors.night-code}"
    textColor: "{colors.night-code-ink}"
    rounded: "5px"
    padding: ".15em .45em"
  quote-block:
    backgroundColor: "{colors.night-file}"
    textColor: "{colors.night-sub}"
    rounded: "{rounded.md}"
    padding: "12px 18px"
---

# Design System: 新帖存档

## Overview

**Creative North Star: "出发信息屏（The Departures Board）"**

这一批新帖就是一块车站出发信息屏：每条帖子是一趟进站的车，时间、帖子、状态排成严格的三列，分区是站台，看完一批按住清空，整屏发车离场。识别度来自三样东西：整块的屏底色（屏黑或机场白）、DIN 系半窄等宽的时刻数字、只给时刻和「当前」的那一种强调色。明确拒绝的参照物是邮件客户端三栏：灰底、细线、蓝色点缀，这里一样都没有。

这是 Operate 工具，标题是主角。1440×900 下左栏一屏能扫 7 到 8 行，行与行之间只靠留白分开，没有线、没有框。系统有两套屏，共用同一组角色变量：夜屏屏黑底、米白字、琥珀时刻；日屏是「机场白屏」，冷白底、深海军蓝字、当前行整行信号黄。默认按时钟切换（7:00 到 19:00 为日屏），也可以固定日屏或夜屏；主题在样式表加载前由 `<head>` 里的内联脚本写到 `html[data-theme]`，不会闪另一套颜色。

动效只有两个签名动作：新帖进站时时间数字翻一次牌，清空本批时整屏逐行上滑离场。其余状态变化都是 .12 到 .2 秒的底色或字色过渡；系统设置减少动态效果时，签名动作直接切换。没有动态背景，没有装饰性动画。

**Key Characteristics:**
- 两套整屏主题（夜屏、日屏），一组角色变量，由 `html[data-theme]` 切换
- 时间、批号、计数一律 Bahnschrift 等宽数字，时刻收窄到 87.5%
- 只有一种强调色：夜屏琥珀、日屏信号黄，只给时刻、当前和等待
- 平面，无阴影；层级靠底色台阶
- 分隔只靠留白，没有分割线，不套框
- 次要操作按意图出现，危险操作长按确认

## Colors

屏幕本身就是颜色的主体：出发屏和阅读区两块大底色，加一种强调色，其余全是从墨色到底色的中性台阶；分区颜色来自数据，只出现在小方块里。

### Primary
- **发车琥珀 Departure Amber**（`night-time`，同值 `night-warn`、`night-pick`）：夜屏唯一的强调色。只给出发屏的时间列、批号「第 128 批」、当前行的「正在看」、等待类状态（补全中、补正文、图片附件保存中、黄色状态灯）、搜索框聚焦描边、键盘焦点环、输入光标和文本选区底色。长按清空时以 32% 透明度（`night-hold-fill`）从左往右灌满按钮。
- **信号黄 Signal Yellow**（`day-sel`，同值 `day-hold-fill`）：日屏的强调色，只以整块底色出现：当前行整行铺黄、长按清空的灌满色。黄块上的字全部是海军蓝墨色，不用黄色写字。日屏的时刻、焦点环、光标、选区都改用海军蓝（`day-time`、`day-pick`）。

### Secondary
状态色，只用于状态文字和状态灯圆点：
- **可读绿**（`night-ok` / `day-ok`）：「可读」、推送和补全正常的状态灯、附件「已存本地」。
- **待办琥珀**（`night-warn` / `day-warn`）：「补全中」「补正文」、警告状态灯、「图片附件保存中」。日屏用深琥珀 `day-warn`，不用信号黄写字。
- **故障红**（`night-bad` / `day-bad`）：「没取到」「仅标题」、断开的状态灯。

### Neutral
夜屏：
- **屏黑 Board Black**（`night-board`）：出发屏和吸顶顶栏的底色；同值用于代码块底（`night-code`）和按下的「全部」的字色（`night-on-ink`）。
- **阅读区黑 Reader Panel**（`night-panel`）：右栏阅读区底，比出发屏亮一级。
- **米白 Platform Ivory**（`night-ink`）：界面正文、行标题、元信息里的分区名和作者；同值用于按下状态的底（`night-on`）和链接（`night-link`）。
- **纯白 Strong**（`night-strong`）：阅读区大标题、当前行标题、正文里的小标题。
- **站台灰 Sub**（`night-sub`）：元信息、列头、未选站台、已读行、占位符、图标默认色。在出发屏底上对比 5.6:1。
- **暗灰 Dim**（`night-dim`）：只给正文代码块的滚动条，不写字（对比只有 2.9:1）。
- **底色台阶**：`night-file`（附件票据、引用、onebox）→ `night-hover` / `night-field`（行悬停、新帖进站光晕起点、搜索框）→ `night-chip`（按钮、选中的站台）→ `night-sel`（当前行）→ `night-chip-hi`（悬停的站台和按钮、滚动条）。每级只亮一点。
- **发丝线**（`night-line`）：只用于搜索框 1px 内描边，以及正文里的表格行线和 `<hr>`。
- **代码字**（`night-code-ink`）：行内代码字色，偏冷的灰蓝。
- **灯箱遮罩**（`night-scrim`）：看大图时盖住全屏。

日屏按同名角色替换：冷白 `day-board`（出发屏，同值用于 `day-code`、`day-file`）、最亮的阅读区 `day-panel`、海军蓝墨色 `day-ink`（同值 `day-time`、`day-on`、`day-link`、`day-pick`、`day-code-ink`）、`day-strong`、`day-sub`、只给滚动条的 `day-dim`，底色台阶 `day-hover` → `day-chip` → `day-chip-hi`，搜索框纯白 `day-field`，`day-line`、`day-scrim`。

### 分区色（归数据所有）
分区颜色不是 token：它取自 linux.do 的分区数据（`#` 加分区 color，缺省 `#8a8a8a`），在出发行和阅读区元信息里画成 7px 方块，在站台开关里画成 8px 方块。

### Named Rules
**The Amber Clock Rule（琥珀只报时）.** 夜屏的琥珀只给时刻、批号、当前、等待和焦点；不做按钮底色、不做标题字色、不做装饰。日屏的黄只以整块底色出现，黄块上写海军蓝。

**The Data Square Rule（分区色只进方块）.** 分区颜色只画在 2px 圆角的小方块里，不染文字、不铺底色、不做边框或侧条。

**The No-Blue Rule（链接不染蓝）.** 链接用墨色加下划线（偏移 3px、粗 1px），原帖链接平时不带线、悬停才出下划线。没有蓝色点缀，这是和邮件客户端划清界限的地方。

**The Same Roles Rule（两屏一组角色）.** 新界面只引用角色变量（`--board`、`--ink`、`--time`……），不写死某一屏的色值；两屏的差异全部由 `html[data-theme]` 下的变量承担。正文 iframe 的样式也从这些变量现取，切屏时重写。

## Typography

**Display Font:** Noto Sans SC（回退 Microsoft YaHei UI、PingFang SC）
**Body Font:** Noto Sans SC（同上）
**Numerals:** Bahnschrift（回退 DIN Alternate、DIN Next、Segoe UI），所有时间、批号、计数
**Mono:** Cascadia Mono（回退 Consolas），只用于正文里的代码

**Character:** Bahnschrift 是 DIN 1451 一系的站牌字，半窄、等宽的时刻数字像出发屏上的翻牌；Noto Sans SC 的 500 和 700 负责可扫的中文标题。数字冷硬对齐，标题清楚。

字体不自托管：这是只在本机 Windows 上用的工具，依赖本机已装的 Bahnschrift（Windows 自带）和 Noto Sans SC（本机装有 NotoSansSC-VF）。本机没有 Cascadia Mono，代码实际显示为 Consolas。

### Hierarchy
- **Display**（`display`；窄屏 25px）：阅读区的帖子标题，全页最大的字，`text-wrap: pretty`。
- **Headline**（`headline`）：顶栏「新帖」，只此一处。
- **Departure Time**（`departure-time`；窄屏 17px）：出发行的时间和顶栏批号。用 `font-stretch: 87.5%` 收窄，`tabular-nums` 对齐；时间的每一位数字是单独的行内块，进站时逐位翻牌。
- **Title**（`title`）：出发行的帖子标题，一行里最亮的字。等待补全的占位行降为 400 字重加站台灰。
- **Body**（`body`）：界面默认字号；空状态提示 14px。
- **Reading**（`reading`，小标题 `reading-h1` / `reading-h2` / `reading-h3`，h4 为 16px）：正文 iframe。段距 1em，小标题上 1.6em、下 .6em，用 Strong 色。
- **Control**（`control`）：长按清空（600）、附件下载（700）、阅读区元信息（400）。
- **Label**（`label`）：站台开关和状态灯；站台计数用 Bahnschrift 12.5px。
- **Meta**（`meta`）：出发行里的分区、作者、图数、回复数，状态列，附件状态。
- **Column**（`column`）：「时间 / 帖子 / 状态」列头，是出发屏的列名，不是眉题。
- **Code**（`code`）：代码块；行内代码 .86em。

### Named Rules
**The Flip-Digit Numerals Rule（数据位用站牌字）.** 凡是时间和计数都加 `.num`（Bahnschrift 加 `tabular-nums`），时刻再收窄到 87.5%；中文字体的数字不出现在数据位上。

**The Title Leads Rule（标题领跑）.** 一行里只有标题用 15.5px、500、墨色；分区、作者、图数一律 12.5px 站台灰。已读行把标题和时间一起退成站台灰，状态写「已读」。

## Layout

桌面是两栏网格：左边出发屏宽 `clamp(520px, 44vw, 660px)`，右边阅读区占满剩余，满视口高，两栏各自独立滚动，滚动条细、用 `chip-hi` 色。出发屏顶栏（「新帖」、批号、两盏状态灯、日夜开关、长按清空）吸顶，底色与出发屏相同。

出发行是三列网格：62px 时间、自适应的帖子、56px 状态，列间 18px；行上下内边距 13px，左右用 `--pad`，悬停和选中的底色整行铺满到出发屏边缘。列头与行用同一套网格，上方留 27px。

阅读区文章最宽 880px，内边距上 66px、左右 96px、下 120px。标题下 18px 是元信息行，再下 33px 是附件票据，再下 36px 是正文。

留白以 3px 为单位：6、9、12、15、18、24、36、48、72、96。组内紧（6 到 12），组间松（18 到 36），列边距 48px。用户规矩是留白按常规的 1.5 倍，所以常见步子是 12 到 18、18 到 27、24 到 36、48 到 72。

窄屏（宽度 900px 以下）：
- 单栏，`--pad` 变为 24px，顶栏上边距 30px。
- 状态灯换到顶栏下面独占一行，长按清空靠右。
- 站台开关不换行，站台列表横向滑动、隐藏滚动条，右缘 44px 渐隐（遮罩）提示还能往右滑；「全选 / 全不选」固定在列表右边。
- 出发行只剩两列（52px 时间、帖子），状态列隐藏，时间 17px。
- 阅读区变成全屏层，从右边滑入（.38s），顶部出现返回按钮；文章内边距 18 / 24 / 72。
- 附件票据的文件名和状态上下叠，下载按钮在右。

触屏设备（`hover: none`）：次要操作常显。

## Elevation & Depth

系统是平的。静止界面不用阴影分层，层级全靠底色台阶：夜屏从 `night-file` 到 `night-chip-hi` 每级亮一点；阅读区比出发屏亮一级（夜屏 `night-panel` 对 `night-board`，日屏 `day-panel` 对 `day-board`）。输入框用 1px 内描边而不是边框。唯一的投影在看大图的灯箱里。

### Shadow Vocabulary
- **灯箱大图**（`box-shadow: 0 12px 48px rgba(0, 0, 0, .35)`）：只给全屏遮罩上的那张图，让它从遮罩上浮起。
- **输入框描边**（`box-shadow: inset 0 0 0 1px var(--line)`）：搜索框静止状态。
- **输入框聚焦**（`box-shadow: inset 0 0 0 1.5px var(--time)`）：搜索框聚焦时整圈换成时刻色。

### Named Rules
**The Lift-Not-Stripe Rule（抬底色，不加侧条）.** 当前行只把整行底色抬一级（夜屏 `night-sel`，日屏整行信号黄），不加左侧色条、不加描边、不加阴影。

**The Flat Board Rule（屏是平的）.** 静止的界面没有投影；要分层就换一级底色。

## Shapes

小圆角，站牌式。分区方块 2px，站台开关 4px（像站台号牌），下载按钮、正文图片和灯箱图 6px，搜索框、开关按钮、图标按钮、附件票据、代码块和引用块 8px，长按清空按钮 7px（单例）。状态灯是 7px 圆点。没有胶囊形，没有大圆角卡片，没有边框：形状全部由底色块表达。图标是自绘的 24 格 SVG 线条图标，1.75 描边、圆头圆角，默认 18px（搜索 16px、外链 15px）。

## Components

### Buttons
干脆、低调，平时是一级底色块，按下就反白。
- **长按清空（Hold to Depart）**：顶栏右侧，38px 高、左右 16px、7px 圆角，`chip` 底、墨色字、13.5px 600。按住 1 秒：灌满色从左往右匀速灌满，按钮缩到 .97；松手不到 300ms 时文字提示「按住不放」1.4 秒再还原；完成时显示「发车」并触发整屏离场。键盘按住空格或回车同样有效。不弹确认框。
- **图标按钮**：36×36、8px 圆角，无底色、站台灰；悬停 `chip` 底、墨色。日夜开关（自动、日屏、夜屏三态轮换）平时透明，顶栏悬停或聚焦时出现，离开后延迟 .3s 再隐藏。
- **附件下载**：32px 高、左右 12px、6px 圆角，墨色 13.5px 700，配 16px 下载或外链图标；悬停 `chip` 底。
- **焦点**：全局 2px 时刻色外描边、偏移 2px；出发行偏移 -2px，收在行内。

### Chips
站台开关（分区筛选）：
- **Style**：32px 高、左右 12px、4px 圆角，8px 分区方块、分区名、Bahnschrift 12.5px 计数。
- **State**：选中是 `chip` 底、墨色字、方块不透明；未选是透明底、站台灰字、方块 35% 透明；悬停 `chip-hi`。「全部」选中时反白（`on` 底、`on-ink` 字、700）。
- **Behavior**：单击只看这一类，再单击回到全部；Ctrl、⌘ 或 Shift 单击多选。「全选 / 全不选」跟在末尾，悬停或聚焦站台条、或正在筛选时出现。

### Cards / Containers
没有卡片。只有两种底色块，都不再往里套块：
- **附件票据**：`file` 底、8px 圆角、上下 14px 左右 18px；四列：文件图标、文件名（14.5px 600，过长省略）、状态（12.5px，已存本地为可读绿、保存中为待办琥珀）、下载按钮。票据之间 9px。
- **正文里的块**：代码块（`code` 底、8px、15px 18px）、引用和 onebox（`file` 底、8px）、行内代码（`code` 底、`code-ink` 字、5px）。

### Inputs / Fields
- **Style**：搜索框 40px 高、8px 圆角、`field` 底、1px 发丝线内描边，16px 放大镜图标，输入字 14px，占位符站台灰。
- **Focus**：整圈描边变 1.5px 时刻色，光标也是时刻色。按 `/` 聚焦搜索。

### Navigation
没有导航栏。顶栏就是出发屏的屏头：「新帖」、批号、状态灯、日夜开关、长按清空，吸顶。键盘上下键或 J/K 换帖，Esc 关灯箱或从阅读区返回列表。

### 出发行（Signature）
出发屏的一行就是一趟车：左列时刻（琥珀、Bahnschrift 半窄 19px），中列帖子标题和一行元信息（分区方块、分区、作者、图数、附件数、回复数），右列状态字（可读、正在看、补全中、补正文、没取到、仅标题、已读）。悬停抬到 `hover` 底；当前行抬到 `sel` 底，标题变纯白、状态变琥珀；日屏当前行整行信号黄，元信息和状态一起换成海军蓝。
- **进站**：新帖插入时，时间的每一位数字依次翻一次牌（.6s，`--ease`，每位错开 70ms，从 -92° 绕 X 轴翻下），同时整行从 `hover` 底色在 2.4s 内淡出。
- **发车**：清空本批时，所有行依次上移 18px 并淡出（.5s，`cubic-bezier(.5, 0, .75, 0)`，每行错开 22ms，最多算到第 24 行）。
- 减少动态效果时两者都直接切换。

### 状态灯
7px 圆点加 13px 站台灰文字，两盏：推送、补全。圆点按状态取可读绿、待办琥珀或故障红；悬停时 title 给出具体原因。

### 阅读区正文
正文在不跑脚本的 sandbox iframe 里渲染，样式由 `frameCss()` 用当前主题变量现场生成，切换日夜时整段重写。正文 16px、行高 1.95；图片 6px 圆角、点击在灯箱里看大图；链接墨色加下划线；表格只有行线；剧透文字模糊 5px，悬停显出。

## Do's and Don'ts

### Do:
- **Do** 让行与行、组与组之间只靠留白分开，留白按常规的 1.5 倍放（行内 13px，组间 18 到 36px，列边距 48px）。
- **Do** 所有时间和计数用 `.num`（Bahnschrift、`tabular-nums`），时刻再收窄到 87.5%。
- **Do** 当前项只抬一级底色：夜屏 `--sel`，日屏整行信号黄配海军蓝字。
- **Do** 次要操作平时隐藏，悬停、聚焦或开始操作时出现，离开后延迟 .3s 再隐藏；触屏设备上常显。
- **Do** 危险操作用长按确认（按住约 1 秒，灌满色从左往右），不弹确认框。
- **Do** 只引用角色变量写颜色，新组件在夜屏和日屏下都要成立。
- **Do** 主题浏览器表面：选区、光标、焦点环、滚动条都从调色板取色。
- **Do** 界面文字一律简体中文。
- **Do** 以浏览器真实渲染画面验收，桌面 1440 宽、手机 375 宽各看一遍，日屏夜屏都看。

### Don't:
- **Don't** 做成邮件客户端三栏：灰底、细线、蓝色点缀。
- **Don't** 大框套小框；附件票据和正文里的代码、引用块就是最多一层。
- **Don't** 加多余的分割线；发丝线只给搜索框描边和正文里的表格、`<hr>`。
- **Don't** 写标语、副标题、眉题或解释性说明文字。
- **Don't** 给选中行加侧边色条、描边或阴影。
- **Don't** 把分区颜色用在方块以外的地方。
- **Don't** 用琥珀或信号黄做装饰、按钮底色或大段文字色；日屏不用黄色写字。
- **Don't** 加动态背景或装饰性动画；动效只有进站翻牌和发车离场。
- **Don't** 给静止的界面加投影。
