---
name: demo-video
description: 制作以真实产品画面为主的演示视频 — 分镜脚本先行，VHS 录终端 + 用户/自动化录屏 GUI + 真实数据查询，配 TTS 旁白与分页字幕，场景独立片段合成（可单场景重做、音轨分离、等待段变速）。当用户说"做产品演示视频 / demo 视频 / 录制演示 / 给 XX 做个 demo / 演示片"时使用。纯设计场景的口播宣传片用 promo-video。
---

# /demo-video — 产品演示视频生产线

与 `promo-video` 互补：promo-video 是**纯设计场景**的口播宣传片；本 skill 做**真实产品画面为主**
的演示片（终端实录 / GUI 实录 / 真实数据查询），设计场景只做开场定位与 CTA。

**自包含**，新机器先跑一次（建 venv、装 edge-tts/numpy、检查 ffmpeg/vhs）：

```bash
SKILL="$(cd "$(dirname "$0")" 2>/dev/null; pwd)"   # 即本 SKILL.md 所在目录
bash "$SKILL/scripts/setup.sh"
```

自带资产（也可复用同机已有的 promo-video venv/脚本，二者同源）：

```bash
$SKILL/.venv/bin/python   # setup.sh 建的 venv（必须 3.10+；3.9 会在 `str | None` 语法上炸）
$SKILL/scripts/tts.py     # edge-tts 按句生成 + 词级时间戳 + 缓存
$SKILL/scripts/render.py  # pages（HTML→PNG）/ captions（字幕透明 PNG）
$SKILL/assets/music/      # CC-BY 配乐（对外发布需署名，见其 LICENSE.md）
$SKILL/templates/base.css # 设计系统（bg-mesh/orb/terminal/card/badge…）— 拷进项目 scenes 旁引用
```

其余依赖：`ffmpeg`、`vhs`（brew），GUI 自动化另需辅助功能权限 + `cliclick`。

**完整真实案例**：ApodexCode 仓库 `demo/video-src/`（mirasim 演示片全部源：storyboard、
scenes、tapes、footage、compose.py、SHOTLIST.md）。新项目直接抄这套结构。

## 工作流（严格按此顺序）

### 0. 脚本先行 — 未经用户确认分镜，不采集任何素材
1. **通读产品/代码**把卖点在实现里坐实（比错误宣传语强一万倍）；用户的表述与代码不符时,
   列差异让用户拍板措辞（如"实时切换"→"下一轮生效"）。
2. 产出**分镜表**（场景号 | 画面 | 旁白草稿）给用户过目。旁白 8±2 句、每句 12~30 字、口语化。
3. 定**命名口径**（产品名/内部代号谁出现在画面）与**敏感信息清单**（索引名、host、token、
   个人文件——一律不得入画；终端里用 `$ES`/`$IDX` 式环境变量在 Hide 段注入）。
4. 设计场景先渲染 PNG 预览给用户看，通过后再继续。

### 1. 素材采集（三路，按可靠度排序）
- **终端/CLI → VHS**（全自动、可重录，首选）：tape 规则见下。
- **GUI → 用户手动录屏**（质量最好，优先争取）：给用户明确的**素材清单**
  （文件名 | 演示步骤 | 最短时长 ≥ 旁白+2s）+ 规格（⌘⇧5 窗口录制、≥1450×820、不录音、
  关键画面停 ≥2s、**先关掉备忘录等敏感窗口**）。素材命名 `s<N>_<slug>.mov` 放 `footage/`。
- **GUI → 自动化截屏**（保底，只做静态截图不做操作流录制）：安全规则见 references/gui-capture.md。

### 2. TTS + 字幕（复用 promo-video 脚本）
```bash
$SKILL/.venv/bin/python $SKILL/scripts/tts.py --out-dir audio \
    --voice zh-CN-YunyangNeural --rate "+7%" --json lines.json   # [{id,text},...]
python make_pages.py    # 按标点分页 ≤22 字/页 → caps.json + pages.json（页时长=字符占比）
$SKILL/.venv/bin/python $SKILL/scripts/render.py captions --json caps.json \
    --out-dir captions --size 1920x1080 --font-size 42 --bottom 66
```
`make_pages.py` 与 caps/pages 的格式直接抄 `demo/video-src/make_pages.py`。

### 3. 合成 — templates/compose.py（场景表驱动，场景独立片段）
把 `templates/compose.py` 拷到工作目录，改 `SCENES` 表。四种场景类型：
- `design`：HTML→4K PNG 静帧（**不要 Ken Burns**，用户反馈缩放特效廉价感强）
- `vhs`：VHS mp4 + 分段变速表 `speed:[(a,b,倍率),…]` — 打字/输出原速，
  模型思考与光标闪烁段 **8~20×**，boot 段 4~5×；变速点靠抽帧确定
- `user`：用户录屏 — 60fps 源可 `slow:0.5` 半速仍顺滑；不够长自动尾帧定格
  （`tpad=stop_mode=clone`）补齐旁白
- `shots`：静态截图组（每帧均分旁白时长）

```bash
python compose.py        # 全部场景 + concat + 配乐闪避 + loudnorm + 分轨
python compose.py s4     # 只重建 s4 片段；再跑一次全量命令即秒级重拼
```
产出：`../<name>.mp4` + `segments/s*.mp4`（独立片段）+ `audio/narration_track.m4a` +
`audio/music_track.m4a`（换音色=重跑 TTS+compose，画面全复用）。

### 4. verify（PASS 才交付）
- `ffprobe`：1080p/30fps、时长符合预期；文件 ≤20MB（IM 上限）
- 响度：`ffmpeg -af loudnorm=print_format=summary -f null -` → Integrated 在 **-14±2.5 LUFS**
- **联络表逐格目检**：`-vf "fps=1/10,scale=640:360,tile=4x3"` — 查字幕压内容/黑屏格/
  顺序错乱（黑屏或缺格 ⇒ 十有八九是 concat 参数问题，见硬坑#1）
- 关键帧抽查：每个真实素材场景的信息主帧 + CTA 尾帧

## VHS tape 规则（每条都是踩过的坑）

- **含双引号/`$` 的命令用反引号包**：`` Type `curl -s "$ES/$IDX/_count"` ``——
  `Type "...\"...\""` 直接 24 个 parser error。
- alias、`export ES=…`、cd 全放 **Hide/Show 段**，观众只看到干净命令与 `$IDX` 变量名。
- **TUI boot 等足再打字**：codex 需 `Sleep 10s`，短了提示词前几个字被吃掉。
- agent 弹权限确认框（"Do you want to create…"）：`Enter` 选 Yes 再等完成，别停在确认框上。
- 一次跑通即可，等待段不用掐时——后期 `speed` 表变速。
- 真实请求消耗真实额度，录前向用户确认 prompt 文案（选输出短且可验证的任务）。

## 硬坑（改合成脚本前必读）

1. **concat 必须 `setsar=1` + 重编码**。分段来源不同（loop 图 SAR=N/A vs 视频 SAR=1:1），
   `-c copy` 拼出来的文件解码错乱（联络表大片黑格、帧序错乱、体积异常）。
2. **字幕 PNG 是 dpr2 的 4K**（3840×2160），overlay 前必须 `scale=1920:1080`,否则整张
   叠出画布外——"字幕没显示"就是它。
3. 所有 `amix` 都要 `normalize=0`；响度统一交给最后的 `loudnorm=I=-14:TP=-1.5`。
4. 静帧多的成片体积骤降（CRF 恒质量），6~8MB 是正常现象不是错误。
5. 设计场景 HTML 底部**预留 ≥170px 给字幕**；VHS 段字幕会压终端最后几行,内容集中在上部即可。
6. ES/HTTP 真实查询先手动跑一遍确认可达与数据形状,再进 tape;`jq` 过滤空 content
   （工具轮的 `"null"` 很难看）、截断长字段 `.[0:200]`、用 `.[-2:]` 取最干净的一问一答。
7. promo-video venv 若是 Python 3.9 建的,用 `python3.13 -m venv` 重建再装
   `edge-tts==7.2.8 numpy`。

## GUI 自动化安全铁律（详见 references/gui-capture.md）

- **同名进程灾难**：两个 VS Code 实例进程都叫 "Code"，`tell process "Code"` 会命中错的那个,
  键击落进用户正在用的窗口。必须 `first application process whose unix id is <pid>` 锁定,
  且**每次点击/键入/截屏前校验前台窗口标题,失败立即中止**（进程重启后 pid 失效,重新解析）。
- 中文输入法拦截 keystroke;webview 对 ⌘V 和菜单 Paste 都可能无响应。终极组合:
  Swift TIS API 切 ABC 布局 + keystroke 英文;`cliclick t:` 只支持 ASCII。
- 用户窗口(承载对话的那个)绝不自动化;误开的面板要向用户说明。
- 截屏前确认桌面无敏感窗口;误截到 token/证件的截图立即删除并提醒用户。
- 临时改动用户状态(加演示账号/开开关)要**登记并在拍完后还原**。

## 交付前检查清单

- [ ] verify 四项全过（规格/响度/联络表/关键帧）
- [ ] 敏感信息复查：索引名、host、token、个人文件名未入画
- [ ] 用户状态已还原（账号/开关/临时文件），误操作已说明
- [ ] 交付物齐：成片 + segments/ + audio 分轨 + 全部源（storyboard/tapes/scenes/compose.py）
- [ ] 若用了 assets/music：对外发布提醒 CC-BY 署名
- [ ] 告知单场景重做方法（`compose.py s<N>` → 全量重拼）
