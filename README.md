# vnc-lite

**简体中文** | [English](#english)

零授权费用的轻量级 VNC 客户端：纯 Python 实现 RFB 3.7 / 3.8 协议与 VNC 密码认证（内置 DES），tkinter 显示画面。

A license-fee-free, lightweight VNC viewer: pure Python implementation of the RFB 3.7 / 3.8 protocol and VNC password authentication (built-in DES), with a tkinter UI.

---

## 简体中文

面向的场景很具体：**Windows 远程连接银河麒麟等 Linux 桌面的旧版 VNC 服务（如 GNOME vino）**，不想为商业 VNC 订阅付费时，装个 Python 就能用。

### 特性

- 纯 Python 实现 **RFB 3.7 / 3.8** 握手，内置 DES 完成 VNC 密码认证，无外部加密库依赖
- 支持安全类型 `2 (VNC password)`，兼容仅提供 legacy 认证的 vino 服务
- 支持 `Raw` 与 `CopyRect` 编码，客户端主动协商 32bpp RGBX 像素格式
- 完整输入：键盘（ASCII 字符、功能键、方向键、数字小键盘、修饰键）、鼠标按键、滚轮
- Windows 客户端关闭本机输入法上下文，按键直接转发到远程（中文输入请在远程桌面内切换输入法）；窗口失焦时自动释放已按下的键，避免 Shift/Ctrl 残留
- **顶部工具栏**（参考 RealVNC Viewer）：连接状态、适应窗口 / 适应桌面 / 缩放（20%–400%）、最大化 / 还原、全屏、发送指令、关闭
- 画面默认「适应窗口」等比缩放居中，不再出现远程屏幕超出本机窗口的问题；手动缩放时自动滚动并保持视图中心；「适应桌面」按远程桌面宽高比调整窗口为合适大小（放得下时 100% 原尺寸，放不下时等比缩小并完整显示，不留黑边）
- **登录界面**：不带参数启动即显示，可输入主机 / IP、端口、密码登录；勾选「记住登录信息」后自动保存，下次启动预填并可在已保存连接列表中点「连接」或双击一键登录
- 预置远程组合键：Ctrl+Alt+Del、Ctrl+Alt+Backspace、Ctrl+Alt+T、Ctrl+Alt+L、Alt+F2、Super
- 单个脚本文件，无安装、无账号、无遥测

### 已知局限

| 限制 | 说明 |
|---|---|
| 仅 VNC 密码认证 | 不支持 Tight / VeNCrypt / TLS（安全类型 16/18/19）；若服务端只开 TLS 需改配置 |
| 仅 Raw / CopyRect | 未实现 ZRLE / Tight 压缩，带宽占用较高，适合局域网；高动态画面可能卡顿 |
| 密码上限 8 字符 | RFB VNC 认证协议本身限制，仅 ASCII |
| 已保存密码非加密 | 「记住登录信息」把密码以 Base64 编码保存在本机配置文件，不是加密；共享电脑请勿勾选 |
| 无剪贴板 / 文件传输 / 音频 | 纯画面与输入转发 |
| 中文输入 | 不在客户端做输入法组合，需在远程桌面内使用其输入法（类似 RealVNC 的“发送按键”模式） |

### 环境要求

- Python 3.9+
- `tkinter`（标准库组件，部分精简发行版未自带）
- Pillow（仅用于把帧缓冲转成 Tk 图像）

> Windows 上若默认 `python` 缺少 `tkinter`（常见于精简版 / 嵌入式发行版），请改用带 Tk 的 Python（如 Anaconda 的 `python.exe`）。

### 安装与使用

```bash
git clone https://github.com/yfeiwu/vnc-lite.git
cd vnc-lite
python -m pip install -r requirements.txt

# 启动登录界面：输入 IP / 端口 / 密码，可记住登录信息并一键登录
python vnc_lite.py

# 直接连接远端 VNC（默认端口 5900，跳过登录界面），按“默认密码”规则取值，均未配置时提示输入
python vnc_lite.py 192.168.1.50:5900

# 直接指定密码
python vnc_lite.py 192.168.1.50:5900 -p Kylin123

# 仅探测服务：协议版本与认证方式
python vnc_lite.py 192.168.1.50:5900 --probe

# 校验内置 DES 实现
python vnc_lite.py --selftest
```

**默认密码取值顺序**：`-p/--password` 参数 → 环境变量 `VNC_PASSWORD` → 脚本（或 exe）同目录下的 `.vnc-lite-password` 文件（首行）→ 交互输入。`.vnc-lite-password` 已加入 `.gitignore`，请勿将真实密码提交到仓库。

#### 命令行参数

| 参数 | 说明 |
|---|---|
| `target` | `host[:port]`，默认端口 5900，也接受 `host::port` 写法；省略时显示登录界面 |
| `-p, --password` | VNC 密码（最多 8 个 ASCII 字符），省略时交互输入 |
| `--probe` | 只建立握手探测认证方式后退出，不进入界面 |
| `--selftest` | 用 DES 标准测试向量校验内置实现 |

#### 登录界面与已保存的连接

不带参数运行（或双击 exe）时会先显示登录窗口：

- **主机 / IP、端口、密码**：主机栏也支持直接粘贴 `192.168.1.50:5900`；密码可点「显示」切换明文；回车即连接
- **记住登录信息**（默认勾选）：登录成功后保存主机、端口与密码；下次启动自动预填；已保存连接按最近使用排序，点击右侧「连接」或双击整行即可一键登录；可点「删除」移除
- **未保存密码的连接**：点击「连接」只回填主机与端口并提示输入密码，不会直接发起认证
- 连接在后台线程进行，连接期间按钮显示「连接中…」，失败原因（端口拒绝、认证失败等）以红色提示显示在按钮右侧，窗口不会卡死

**保存位置**：用户主目录下的 `.vnc-lite.json`（Windows 为 `C:\Users\<用户名>\.vnc-lite.json`），可用环境变量 `VNC_LITE_CONFIG` 指定其他路径。密码仅做 Base64 编码（**不是加密**），POSIX 下设 `0600` 权限；共享电脑建议取消勾选「记住登录信息」。最多保留 20 条记录，界面显示最近 8 条。

#### 顶部工具栏

连接成功后窗口顶部显示状态栏与操作按钮，布局参考 RealVNC Viewer：

| 区域 | 内容 | 说明 |
|---|---|---|
| 左侧 | ● 状态圆点 + 连接信息 | 显示 `已连接 · 主机:端口 · 远程分辨率`；断开后圆点变红并显示原因 |
| 右侧 | 适应窗口 | 默认开启；按窗口大小等比缩放并居中，窗口尺寸变化时自动重算 |
| | 适应桌面 | 按远程桌面宽高比把窗口调整为合适大小并居中：本机放得下时为 100% 原尺寸；放不下时等比缩小，完整显示桌面、无滚动条，不会简单最大化 |
| | － / 百分比 / ＋ | 手动缩放，步进 25%，范围 20%–400%；点击百分比恢复 100% 并显示滚动条 |
| | 最大化 / 还原 | 切换窗口最大化状态 |
| | 全屏 / 退出全屏 | 隐藏工具栏沉浸显示；快捷键 `F11` 切换，`Esc` 退出 |
| | 发送指令 ▾ | 向远程发送组合键：Ctrl+Alt+Del、Ctrl+Alt+Backspace、Ctrl+Alt+T、Ctrl+Alt+L、Alt+F2、Super |
| | 关闭 | 断开连接并退出 |

缩放比例变化时，鼠标事件坐标会按当前比例与偏移换算回远程帧缓冲坐标，因此点击与拖动在任意缩放下均定位准确。

### 免安装版（单文件 EXE）

目标机器没有 Python 时，可按需在本地打包为单个 `vnc-lite.exe`（约 18 MB，无需安装 Python 或任何依赖）。**GitHub Releases 只发布源码与变更说明，不提供预编译 exe**，请按以下命令自行构建（需要一台装有带 tkinter 的 Python 的 Windows 机器）：

```powershell
.\build.ps1
# 或指定带 tkinter 的 Python：
.\build.ps1 -Python C:\Users\you\anaconda3\python.exe
```

构建产物位于 `dist\vnc-lite.exe`，可直接复制到任意 Windows 机器双击使用：

```powershell
.\vnc-lite.exe                                 # 登录界面
.\vnc-lite.exe 192.168.1.50:5900
.\vnc-lite.exe 192.168.1.50:5900 -p Kylin123
```

说明：

- `build.ps1` 会在项目目录下创建隔离的 `.venv-build` 环境再调用 PyInstaller，不污染本机 Python；Anaconda 基础环境自带的旧版 `pathlib` 包会阻止 PyInstaller 运行，因此不要直接在 base 环境中打包
- 单文件 EXE 首次启动需解压运行时到临时目录，会慢 1–2 秒
- 未做代码签名，首次运行可能被 Windows SmartScreen 提示，选择「仍要运行」即可

### 服务端配置（以银河麒麟 V10 自带 vino 为例）

麒麟「设置 → 系统 → 远程桌面」开启后，建议用命令行统一配置并重启服务：

```bash
gsettings set org.gnome.vino enabled true
gsettings set org.gnome.vino authentication-methods "['vnc']"
gsettings set org.gnome.vino require-encryption false
gsettings set org.gnome.vino prompt-enabled false
gsettings set org.gnome.vino view-only false
gsettings set org.gnome.vino vnc-password "$(echo -n 'Kylin123' | base64)"

# 校验密码已写入
gsettings get org.gnome.vino vnc-password | tr -d "'" | base64 -d; echo

# 重启 vino-server
pkill vino-server; sleep 1
/usr/lib/vino/vino-server >/dev/null 2>&1 &
```

要点：

- 密码必须 **不超过 8 个 ASCII 字符**，否则 VNC 认证（DES 取前 8 字节）必然失败
- 关闭 `prompt-enabled`，避免连接时本机弹出确认框无人点击导致超时
- 防火墙放行 `5900/tcp`
- 麒麟自带的 vino 共享**当前已登录的桌面会话**，本机需保持登录

### 工作原理

```
TCP 5900
  → 服务端发版本号 (RFB 003.007/003.008)
  → 协商安全类型：优先 2 (VNC password)
  → 16 字节 challenge → 内置 DES 加密应答 → SecurityResult
  → ClientInit(shared=1) → ServerInit(宽/高/像素格式/桌面名)
  → SetPixelFormat(32bpp little-endian RGBX) + SetEncodings(Raw, CopyRect)
  → 循环：FramebufferUpdateRequest ↔ FramebufferUpdate
  → bytearray 帧缓冲 → Pillow(Image.frombytes "RGBX") → Tk PhotoImage
```

输入事件按 RFB 协议编码为 `KeyEvent`（X11 keysym）与 `PointerEvent`（按键掩码 + 坐标）发回服务端。

### 项目结构

```
vnc-lite/
├── vnc_lite.py       # 全部实现：内置 DES、RFB 客户端、登录界面、tkinter 界面
├── build.ps1         # PyInstaller 单文件免安装版构建脚本
├── requirements.txt  # Pillow
├── LICENSE           # MIT
└── README.md
```

### 验证状态

- `--selftest`：DES 标准向量 `133457799BBCDFF1 / 0123456789ABCDEF → 85E813540F0AB405` 通过
- `--probe`：对银河麒麟 V10 vino 服务实测返回 `RFB 003.007`，认证方式 `18(TLS), 2(VNC password)`
- 认证链路：错误密码时服务端正确返回认证失败，说明握手与 DES 应答编码正确
- 画面渲染与输入：已实现，并使用本地模拟 RFB 3.7 服务（1280×800）验证了适应窗口缩放（96%）与工具栏布局；欢迎在真实麒麟环境下实测并提交 issue
- 顶部工具栏：状态显示、适应窗口、缩放、最大化、全屏、发送指令、关闭均已实现
- 登录界面：已用本地模拟 RFB 3.7 服务验证表单校验（空主机、端口非数字/越界、空密码）、连接失败提示与按钮恢复、成功登录后保存连接、已保存连接一键登录、删除记录与密码显示切换

### 安全提示

- VNC 密码认证为旧式 DES 挑战应答，强度有限，仅建议在可信局域网或经由 SSH 隧道使用
- 请仅远程管理你本人所有或已获授权的设备，并遵守所在单位的网络安全管理制度
- 本项目不提供任何绕过认证的能力

### 许可证

[MIT](LICENSE)

---

## English

Built for one specific job: **connecting from Windows to legacy VNC servers on Linux desktops such as Kylin (e.g. GNOME vino)** without paying for a commercial VNC subscription — anywhere Python runs is enough.

### Features

- Pure-Python **RFB 3.7 / 3.8** handshake; built-in DES completes VNC password authentication with no external crypto library
- Supports security type `2 (VNC password)` and works with vino servers that only offer legacy authentication
- Supports `Raw` and `CopyRect` encodings; the client explicitly requests 32bpp RGBX pixel format
- Complete input: keyboard (ASCII characters, function keys, arrow keys, numeric keypad, modifiers), mouse buttons and wheel
- On Windows the client disables the local IME context so keystrokes go straight to the remote side (for Chinese input, switch to the remote desktop's own IME); when the window loses focus all held keys are released to avoid stuck Shift/Ctrl
- **Top toolbar** (inspired by RealVNC Viewer): connection status, Fit to window / Fit desktop / zoom (20%–400%), maximize / restore, fullscreen, send commands, close
- The view defaults to **Fit to window** (uniform scale, centered), so the remote desktop no longer overflows the local window; manual zoom scrolls automatically and keeps the view centered; **Fit desktop** resizes the window to the remote desktop's aspect ratio (100% when it fits; otherwise scales down uniformly to show the whole desktop with no letterboxing and no forced maximize)
- **Login window**: shown when started without arguments; enter host / IP, port and password; with "Remember login" checked, the entry is saved automatically, pre-filled next time, and can be launched with one click from the saved-connections list (click "Connect" or double-click the row)
- Preset remote key combinations: Ctrl+Alt+Del, Ctrl+Alt+Backspace, Ctrl+Alt+T, Ctrl+Alt+L, Alt+F2, Super
- Single script file: no installation, no account, no telemetry

### Known limitations

| Limitation | Notes |
|---|---|
| VNC password authentication only | No Tight / VeNCrypt / TLS (security types 16/18/19); if the server only offers TLS, its configuration must be changed |
| Raw / CopyRect only | No ZRLE / Tight compression; bandwidth use is higher, suitable for LANs; high-motion screens may stutter |
| Password limited to 8 characters | Inherent to the RFB VNC authentication scheme; ASCII only |
| Saved passwords are not encrypted | "Remember login" stores the password Base64-encoded in a local config file, which is encoding, not encryption; do not enable it on shared computers |
| No clipboard / file transfer / audio | Only framebuffer and input forwarding |
| Chinese input | No IME composition on the client; use the remote desktop's own IME (similar to RealVNC's "send keys" mode) |

### Requirements

- Python 3.9+
- `tkinter` (part of the standard library, but missing from some minimal distributions)
- Pillow (only used to convert the framebuffer into a Tk image)

> On Windows, if the default `python` lacks `tkinter` (common with stripped-down or embedded distributions), use a Python build that includes Tk, such as Anaconda's `python.exe`.

### Installation and usage

```bash
git clone https://github.com/yfeiwu/vnc-lite.git
cd vnc-lite
python -m pip install -r requirements.txt

# Start the login window: enter IP / port / password, optionally remember it for one-click login
python vnc_lite.py

# Connect directly (port 5900 by default, skipping the login window); password follows the "default password" rules, prompts if none is configured
python vnc_lite.py 192.168.1.50:5900

# Specify the password explicitly
python vnc_lite.py 192.168.1.50:5900 -p Kylin123

# Probe the service only: protocol version and security types
python vnc_lite.py 192.168.1.50:5900 --probe

# Verify the built-in DES implementation
python vnc_lite.py --selftest
```

**Default password resolution order**: `-p/--password` argument → `VNC_PASSWORD` environment variable → first line of the `.vnc-lite-password` file next to the script (or exe) → interactive prompt. `.vnc-lite-password` is listed in `.gitignore`; never commit real passwords.

#### Command-line arguments

| Argument | Description |
|---|---|
| `target` | `host[:port]`, default port 5900, `host::port` is also accepted; omit to show the login window |
| `-p, --password` | VNC password (up to 8 ASCII characters); prompts if omitted |
| `--probe` | Perform the handshake to detect security types and exit without opening the UI |
| `--selftest` | Validate the built-in DES implementation against the standard DES test vector |

#### Login window and saved connections

Started without arguments (or by double-clicking the exe), the login window appears first:

- **Host / IP, Port, Password**: the host field accepts a pasted `192.168.1.50:5900`; click "显示" (Show) to reveal the password; press Enter to connect
- **Remember login** (checked by default): on success the host, port and password are saved, pre-filled on next launch; saved connections are ordered by recent use, click "连接" (Connect) on the right or double-click the row for one-click login; click "删除" (Delete) to remove an entry
- **Entry without a saved password**: clicking "连接" only fills in the host and port and asks for the password; it does not start authentication
- Connecting runs on a background thread; the button shows "连接中…" (Connecting…) while the failure reason (connection refused, authentication failed, etc.) appears in red next to the button, so the window stays responsive

**Storage**: `.vnc-lite.json` in the user's home directory (`C:\Users\<user>\.vnc-lite.json` on Windows); override with the `VNC_LITE_CONFIG` environment variable. Passwords are Base64-encoded (**not encrypted**) and the file is created with mode `0600` on POSIX; leave "Remember login" unchecked on shared machines. Up to 20 entries are kept, 8 are shown in the list.

#### Top toolbar

After a successful connection, a status bar and action buttons appear at the top of the window, laid out after RealVNC Viewer:

| Area | Control | Description |
|---|---|---|
| Left | ● status dot + connection info | Shows `已连接 · host:port · remote resolution`; on disconnect the dot turns red and shows the reason |
| Right | 适应窗口 (Fit to window) | Enabled by default; scales uniformly to the window size and centers the view; recalculated when the window is resized |
| | 适应桌面 (Fit desktop) | Resizes the window to a suitable size for the remote desktop's aspect ratio and centers it: 100% when it fits on screen; otherwise scales down uniformly to show the complete desktop with no scrollbars, never simply maximized |
| | − / percentage / + | Manual zoom in 25% steps, range 20%–400%; click the percentage to return to 100% with scrollbars |
| | 最大化 / 还原 (Maximize / Restore) | Toggle window maximized state |
| | 全屏 / 退出全屏 (Fullscreen / Exit fullscreen) | Immersive view with the toolbar hidden; toggle with `F11`, exit with `Esc` |
| | 发送指令 ▾ (Send commands) | Send key combinations to the remote: Ctrl+Alt+Del, Ctrl+Alt+Backspace, Ctrl+Alt+T, Ctrl+Alt+L, Alt+F2, Super |
| | 关闭 (Close) | Disconnect and exit |

When the zoom level changes, mouse event coordinates are converted back to framebuffer coordinates using the current scale and offset, so clicks and drags remain accurate at any zoom level.

### Standalone executable (single-file EXE)

When the target machine has no Python, build a single `vnc-lite.exe` locally on demand (about 18 MB; no Python or other dependencies required). **GitHub Releases publish source code and changelogs only, no prebuilt exe**; build it yourself with the commands below (requires a Windows machine with a tkinter-enabled Python):

```powershell
.\build.ps1
# Or point to a Python that includes tkinter:
.\build.ps1 -Python C:\Users\you\anaconda3\python.exe
```

The artifact is written to `dist\vnc-lite.exe` and can be copied to any Windows machine and double-clicked:

```powershell
.\vnc-lite.exe                                 # login window
.\vnc-lite.exe 192.168.1.50:5900
.\vnc-lite.exe 192.168.1.50:5900 -p Kylin123
```

Notes:

- `build.ps1` creates an isolated `.venv-build` environment in the project directory before invoking PyInstaller, so the local Python installation is untouched; Anaconda's base environment ships an old `pathlib` package that blocks PyInstaller, so do not build directly in the base environment
- The single-file EXE unpacks its runtime to a temporary directory on first launch, adding 1–2 seconds
- The binary is unsigned, so Windows SmartScreen may warn on first run; choose "Run anyway"

### Server setup (Kylin V10 built-in vino as an example)

After enabling it in Kylin's Settings → System → Remote Desktop, it is more reliable to configure it from the command line and restart the service:

```bash
gsettings set org.gnome.vino enabled true
gsettings set org.gnome.vino authentication-methods "['vnc']"
gsettings set org.gnome.vino require-encryption false
gsettings set org.gnome.vino prompt-enabled false
gsettings set org.gnome.vino view-only false
gsettings set org.gnome.vino vnc-password "$(echo -n 'Kylin123' | base64)"

# Verify the password was stored
gsettings get org.gnome.vino vnc-password | tr -d "'" | base64 -d; echo

# Restart vino-server
pkill vino-server; sleep 1
/usr/lib/vino/vino-server >/dev/null 2>&1 &
```

Key points:

- The password must be **no longer than 8 ASCII characters**; otherwise VNC authentication (DES uses only the first 8 bytes) will always fail
- Disable `prompt-enabled` so a confirmation dialog on the remote machine cannot time out when nobody clicks it
- Allow `5900/tcp` through the firewall
- Kylin's built-in vino shares the **currently logged-in desktop session**; the machine must stay logged in

### How it works

```
TCP 5900
  → Server sends protocol version (RFB 003.007/003.008)
  → Negotiate security type: prefer 2 (VNC password)
  → 16-byte challenge → DES-encrypted response → SecurityResult
  → ClientInit(shared=1) → ServerInit(width/height/pixel format/desktop name)
  → SetPixelFormat(32bpp little-endian RGBX) + SetEncodings(Raw, CopyRect)
  → Loop: FramebufferUpdateRequest ↔ FramebufferUpdate
  → bytearray framebuffer → Pillow (Image.frombytes "RGBX") → Tk PhotoImage
```

Input events are encoded per the RFB protocol as `KeyEvent` (X11 keysym) and `PointerEvent` (button mask + coordinates) and sent back to the server.

### Project layout

```
vnc-lite/
├── vnc_lite.py       # Entire implementation: built-in DES, RFB client, login window, tkinter UI
├── build.ps1         # PyInstaller single-file executable build script
├── requirements.txt  # Pillow
├── LICENSE           # MIT
└── README.md
```

### Verification status

- `--selftest`: standard DES vector `133457799BBCDFF1 / 0123456789ABCDEF → 85E813540F0AB405` passes
- `--probe`: against Kylin V10's vino service returns `RFB 003.007`, security types `18(TLS), 2(VNC password)`
- Authentication path: a wrong password makes the server return authentication failure, confirming the handshake and DES response encoding
- Rendering and input: implemented; Fit to window scaling (96%) and toolbar layout verified against a local mock RFB 3.7 server (1280×800); real-device reports from Kylin environments are welcome via issues
- Top toolbar: status display, Fit to window, zoom, maximize, fullscreen, send commands and close are all implemented
- Login window: verified against a local mock RFB 3.7 server — form validation (empty host, non-numeric/out-of-range port, empty password), failure message and button recovery, saving after a successful login, one-click login from saved connections, deleting entries and toggling password visibility

### Security notes

- VNC password authentication is the legacy DES challenge-response scheme and offers limited strength; use it only on trusted LANs or through an SSH tunnel
- Only manage devices you own or are authorized to access, and follow your organization's network security policies
- This project provides no ability to bypass authentication

### License

[MIT](LICENSE)
