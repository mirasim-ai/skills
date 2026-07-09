# GUI 采集(macOS)— 自动化截屏的安全操作手册

结论先行:**能让用户手动录屏就手动**(⌘⇧5,质量最好、零风险);自动化只用于静态截图,
且必须遵守下面的铁律。每一条都对应一次真实事故。

## 权限与工具

| 能力 | 需要 | 检测 |
|---|---|---|
| 键鼠/窗口控制(osascript System Events) | 辅助功能(Accessibility) | `osascript -e 'tell application "System Events" to get name of window 1 of (first application process whose frontmost is true)'` 报 -1719 即未授权 |
| 截屏 `screencapture` | 屏幕录制权限 | `screencapture -x /tmp/t.png` 出全黑即未授权 |
| 鼠标点击 | `brew install cliclick` | `cliclick p` 输出坐标 |

## 铁律(按事故严重度排序)

1. **同名进程锁定**。两个 VS Code(不同 user-data-dir、或重启前后)进程都叫 "Code",
   `tell process "Code"` 命中哪个凭运气——键击会落进**用户正在用的窗口**。
   - 先枚举:遍历 `every application process whose name is "Code"`,打印 `unix id` + 各窗口名;
   - 之后一律 `first application process whose unix id is <pid>`;
   - 进程重启(插件更新、用户重启编辑器)后 pid 失效,**重新枚举**,不要沿用旧 pid。

2. **每一次点击/键入/截屏之前,都要校验前台窗口标题**;校验失败**立即中止**,不做兜底点击:
   ```applescript
   tell application "System Events"
     set p to first application process whose unix id is 36405
     tell p
       set frontmost to true
       delay 0.3
       perform action "AXRaise" of (first window whose name contains "mirofish")
       delay 0.5
       if name of window 1 does not contain "mirofish" then error "verify failed"
     end tell
   end tell
   ```
   注意:shell 里 `osascript … && cliclick …` 的短路只保护第一步,**校验和动作要在同一段
   AppleScript 里**,或校验失败时 exit 非零并确认后续命令没被执行。

3. **绝不自动化承载当前对话的窗口**(Claude 插件面板所在窗口):键击会打进和你对话的输入框。
   误开的面板/标签要向用户说明,让用户自己关。

4. **敏感信息**:
   - 截屏前让用户关掉备忘录、密码管理器等窗口(真实事故:误截到桌面备忘录上的完整 OAuth token
     与证件文件);
   - 误截立即 `rm` 并告知用户;
   - 演示画面中的 host/索引名/token 用环境变量或 UI 自带打码。

5. **状态改动登记-还原**:为画面临时加的账号、打开的开关,拍完立即还原并向用户报告
   (`mirasim accounts remove <id>`、开关点回去、临时文件删除)。

## 已踩坑的输入方法矩阵(VS Code webview 输入框)

| 方法 | 结果 |
|---|---|
| `keystroke "中文"` | ❌ 被 IME 拦截成候选词 |
| `pbcopy` + `keystroke "v" using command down` | ❌ webview 不响应(编辑器全局粘贴钩子吞掉) |
| 菜单 Edit→Paste | ❌ 同样不响应 |
| `cliclick t:"中文"` | ❌ 仅支持 ASCII |
| **Swift TIS 切 ABC 布局 + `keystroke` 英文** | ✅ 唯一稳定方案 |

切输入法(一次性,~10s 编译):
```swift
// swift /tmp/switch_abc.swift
import Carbon
let list = TISCreateInputSourceList(nil, false).takeRetainedValue() as! [TISInputSource]
for s in list {
  if let p = TISGetInputSourceProperty(s, kTISPropertyInputSourceID) {
    let id = Unmanaged<CFString>.fromOpaque(p).takeUnretainedValue() as String
    if id == "com.apple.keylayout.ABC" { TISSelectInputSource(s) }
  }
}
```
演示 prompt 直接用英文即可(编码场景画面里英文自然)。

## 窗口摆位与截屏

- 主屏逻辑分辨率常只有 ~1512×982:窗口设 `{28,60} 1450×820`,底部避开 Dock(y+h ≤ 880);
  外接屏窗口 y 为负,先挪回主屏再截。
- 截屏区域跟窗口一致:`screencapture -x -R28,60,1450,820 out.png`(Retina 输出 2x,
  2900×1640,比例≈16:9,合成时 `scale=3840:-2,crop=3840:2160` 即可)。
- 点击坐标换算:截图像素 ÷2(Retina)+ 窗口原点 `(28,60)`。改过窗口尺寸后重算。

## 用户手动录屏的素材验收

- 逐个 `ffprobe`:分辨率(≥1450 宽)、fps(60 最好,慢放余量)、时长;
- **时长 < 旁白**是常态,不要退回重录:60fps 源 `setpts` 0.5~0.9x 慢放依然顺滑,
  再不够用 `tpad=stop_mode=clone` 尾帧定格(信息密度高的页面定格反而利于阅读);
- 抽首尾帧确认内容起止点,开头的窗口调整/鼠标寻位可 trim 掉。
