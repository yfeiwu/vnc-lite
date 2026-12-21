#!/usr/bin/env python3
"""vnc_lite.py - 轻量级免费 VNC 客户端（RFB 3.7 / 3.8，VNC 密码认证，Raw/CopyRect）

依赖：Python 3.9+、tkinter、Pillow
用法：
    python vnc_lite.py 192.168.237.170:5900
    python vnc_lite.py 192.168.237.170:5900 -p Kylin123
    python vnc_lite.py 192.168.237.170:5900 --probe     # 只探测服务与认证方式
    python vnc_lite.py --selftest                        # 校验内置 DES
"""
import argparse
import getpass
import queue
import socket
import struct
import sys
import threading

# --------------------------------------------------------------------------
# 纯 Python DES（VNC 认证使用，仅 8 字节密钥，只取密码前 8 个字符）
# --------------------------------------------------------------------------
_IP = [58, 50, 42, 34, 26, 18, 10, 2, 60, 52, 44, 36, 28, 20, 12, 4,
       62, 54, 46, 38, 30, 22, 14, 6, 64, 56, 48, 40, 32, 24, 16, 8,
       57, 49, 41, 33, 25, 17, 9, 1, 59, 51, 43, 35, 27, 19, 11, 3,
       61, 53, 45, 37, 29, 21, 13, 5, 63, 55, 47, 39, 31, 23, 15, 7]
_FP = [40, 8, 48, 16, 56, 24, 64, 32, 39, 7, 47, 15, 55, 23, 63, 31,
       38, 6, 46, 14, 54, 22, 62, 30, 37, 5, 45, 13, 53, 21, 61, 29,
       36, 4, 44, 12, 52, 20, 60, 28, 35, 3, 43, 11, 51, 19, 59, 27,
       34, 2, 42, 10, 50, 18, 58, 26, 33, 1, 41, 9, 49, 17, 57, 25]
_E = [32, 1, 2, 3, 4, 5, 4, 5, 6, 7, 8, 9, 8, 9, 10, 11, 12, 13, 12, 13, 14,
      15, 16, 17, 16, 17, 18, 19, 20, 21, 20, 21, 22, 23, 24, 25, 24, 25, 26,
      27, 28, 29, 28, 29, 30, 31, 32, 1]
_P = [16, 7, 20, 21, 29, 12, 28, 17, 1, 15, 23, 26, 5, 18, 31, 10,
      2, 8, 24, 14, 32, 27, 3, 9, 19, 13, 30, 6, 22, 11, 4, 25]
_PC1 = [57, 49, 41, 33, 25, 17, 9, 1, 58, 50, 42, 34, 26, 18, 10, 2, 59, 51,
        43, 35, 27, 19, 11, 3, 60, 52, 44, 36, 63, 55, 47, 39, 31, 23, 15, 7,
        62, 54, 46, 38, 30, 22, 14, 6, 61, 53, 45, 37, 29, 21, 13, 5, 28, 20,
        12, 4]
_PC2 = [14, 17, 11, 24, 1, 5, 3, 28, 15, 6, 21, 10, 23, 19, 12, 4, 26, 8, 16,
        7, 27, 20, 13, 2, 41, 52, 31, 37, 47, 55, 30, 40, 51, 45, 33, 48, 44,
        49, 39, 56, 34, 53, 46, 42, 50, 36, 29, 32]
_SHIFTS = [1, 1, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 1]
_SBOX = [
    [14, 4, 13, 1, 2, 15, 11, 8, 3, 10, 6, 12, 5, 9, 0, 7, 0, 15, 7, 4, 14, 2,
     13, 1, 10, 6, 12, 11, 9, 5, 3, 8, 4, 1, 14, 8, 13, 6, 2, 11, 15, 12, 9,
     7, 3, 10, 5, 0, 15, 12, 8, 2, 4, 9, 1, 7, 5, 11, 3, 14, 10, 0, 6, 13],
    [15, 1, 8, 14, 6, 11, 3, 4, 9, 7, 2, 13, 12, 0, 5, 10, 3, 13, 4, 7, 15, 2,
     8, 14, 12, 0, 1, 10, 6, 9, 11, 5, 0, 14, 7, 11, 10, 4, 13, 1, 5, 8, 12,
     6, 9, 3, 2, 15, 13, 8, 10, 1, 3, 15, 4, 2, 11, 6, 7, 12, 0, 5, 14, 9],
    [10, 0, 9, 14, 6, 3, 15, 5, 1, 13, 12, 7, 11, 4, 2, 8, 13, 7, 0, 9, 3, 4,
     6, 10, 2, 8, 5, 14, 12, 11, 15, 1, 13, 6, 4, 9, 8, 15, 3, 0, 11, 1, 2,
     12, 5, 10, 14, 7, 1, 10, 13, 0, 6, 9, 8, 7, 4, 15, 14, 3, 11, 5, 2, 12],
    [7, 13, 14, 3, 0, 6, 9, 10, 1, 2, 8, 5, 11, 12, 4, 15, 13, 8, 11, 5, 6, 15,
     0, 3, 4, 7, 2, 12, 1, 10, 14, 9, 10, 6, 9, 0, 12, 11, 7, 13, 15, 1, 3,
     14, 5, 2, 8, 4, 3, 15, 0, 6, 10, 1, 13, 8, 9, 4, 5, 11, 12, 7, 2, 14],
    [2, 12, 4, 1, 7, 10, 11, 6, 8, 5, 3, 15, 13, 0, 14, 9, 14, 11, 2, 12, 4, 7,
     13, 1, 5, 0, 15, 10, 3, 9, 8, 6, 4, 2, 1, 11, 10, 13, 7, 8, 15, 9, 12,
     5, 6, 3, 0, 14, 11, 8, 12, 7, 1, 14, 2, 13, 6, 15, 0, 9, 10, 4, 5, 3],
    [12, 1, 10, 15, 9, 2, 6, 8, 0, 13, 3, 4, 14, 7, 5, 11, 10, 15, 4, 2, 7, 12,
     9, 5, 6, 1, 13, 14, 0, 11, 3, 8, 9, 14, 15, 5, 2, 8, 12, 3, 7, 0, 4, 10,
     1, 13, 11, 6, 4, 3, 2, 12, 9, 5, 15, 10, 11, 14, 1, 7, 6, 0, 8, 13],
    [4, 11, 2, 14, 15, 0, 8, 13, 3, 12, 9, 7, 5, 10, 6, 1, 13, 0, 11, 7, 4, 9,
     1, 10, 14, 3, 5, 12, 2, 15, 8, 6, 1, 4, 11, 13, 12, 3, 7, 14, 10, 15, 6,
     8, 0, 5, 9, 2, 6, 11, 13, 8, 1, 4, 10, 7, 9, 5, 0, 15, 14, 2, 3, 12],
    [13, 2, 8, 4, 6, 15, 11, 1, 10, 9, 3, 14, 5, 0, 12, 7, 1, 15, 13, 8, 10, 3,
     7, 4, 12, 5, 6, 11, 0, 14, 9, 2, 7, 11, 4, 1, 9, 12, 14, 2, 0, 6, 10, 13,
     15, 3, 5, 8, 2, 1, 14, 7, 4, 10, 8, 13, 15, 12, 9, 0, 3, 5, 6, 11],
]


def _permute(value, table, in_bits):
    out = 0
    for pos in table:
        out = (out << 1) | ((value >> (in_bits - pos)) & 1)
    return out


def _key_schedule(key_int):
    k = _permute(key_int, _PC1, 64)
    c, d = k >> 28, k & 0x0FFFFFFF
    subkeys = []
    for shift in _SHIFTS:
        c = ((c << shift) | (c >> (28 - shift))) & 0x0FFFFFFF
        d = ((d << shift) | (d >> (28 - shift))) & 0x0FFFFFFF
        subkeys.append(_permute((c << 28) | d, _PC2, 56))
    return subkeys


def _encrypt_block(block_int, subkeys):
    v = _permute(block_int, _IP, 64)
    left, right = v >> 32, v & 0xFFFFFFFF
    for k in subkeys:
        x = _permute(right, _E, 32) ^ k
        s_out = 0
        for i in range(8):
            chunk = (x >> (42 - 6 * i)) & 0x3F
            row = ((chunk & 0x20) >> 4) | (chunk & 1)
            col = (chunk >> 1) & 0x0F
            s_out = (s_out << 4) | _SBOX[i][row * 16 + col]
        left, right = right, left ^ _permute(s_out, _P, 32)
    return _permute((right << 32) | left, _FP, 64)


def vnc_response(password, challenge):
    """按 RFB VNC-Authentication 计算 16 字节应答。"""
    raw = password.encode("latin-1", "ignore")[:8]
    key = raw + b"\x00" * (8 - len(raw))
    key = bytes(int(f"{b:08b}"[::-1], 2) for b in key)
    subkeys = _key_schedule(int.from_bytes(key, "big"))
    out = b""
    for i in range(0, 16, 8):
        block = int.from_bytes(challenge[i:i + 8], "big")
        out += _encrypt_block(block, subkeys).to_bytes(8, "big")
    return out


def _selftest():
    key = int("133457799BBCDFF1", 16)
    block = int("0123456789ABCDEF", 16)
    got = _encrypt_block(block, _key_schedule(key))
    ok = got == int("85E813540F0AB405", 16)
    print(f"DES self-test: {'PASS' if ok else 'FAIL'} ({got:016X})")
    return 0 if ok else 1


# --------------------------------------------------------------------------
# RFB 客户端
# --------------------------------------------------------------------------
class VNCError(RuntimeError):
    pass


class VNCConnection:
    RAW, COPYRECT = 0, 1

    def __init__(self, host, port=5900, timeout=10):
        self.host, self.port = host, port
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        self._send_lock = threading.Lock()
        self.width = self.height = 0
        self.name = ""
        self.fb = bytearray()
        self.pixfmt = None

    # ---- 基础收发 ----
    def _recv(self, n):
        buf = bytearray()
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise VNCError("连接被服务器关闭")
            buf += chunk
        return bytes(buf)

    def _send(self, data):
        with self._send_lock:
            self.sock.sendall(data)

    # ---- 握手 ----
    def handshake(self, password=None, allow_none=False):
        banner = self._recv(12)
        if not banner.startswith(b"RFB "):
            raise VNCError(f"不是 VNC 服务: {banner!r}")
        minor = int(banner[8:11])
        version = b"RFB 003.008\n" if minor >= 8 else banner
        self._send(version)

        if minor >= 7:  # 3.7 起：类型数量 + 类型列表
            ntypes = self._recv(1)[0]
            if ntypes == 0:
                rlen = struct.unpack(">I", self._recv(4))[0]
                raise VNCError("服务器拒绝: " + self._recv(rlen).decode("utf-8", "replace"))
            types = list(self._recv(ntypes))
        else:  # 3.3：服务端直接返回 4 字节 security-type
            types = [struct.unpack(">I", self._recv(4))[0]]

        self.security_types = types
        if 2 in types:
            chosen = 2
        elif 1 in types and allow_none:
            chosen = 1
        else:
            raise VNCError(
                f"服务器仅提供安全类型 {types}，不支持 VNC 密码认证(2)。"
                "请在麒麟端执行: gsettings set org.gnome.vino authentication-methods \"['vnc']\""
            )
        self._send(bytes([chosen]))

        if chosen == 2:
            if password is None:
                raise VNCError("需要 VNC 密码")
            challenge = self._recv(16)
            self._send(vnc_response(password, challenge))

        if minor >= 8 or (minor >= 7 and chosen == 2):
            result = struct.unpack(">I", self._recv(4))[0]
            if result != 0:
                reason = ""
                if minor >= 8:
                    try:
                        rlen = struct.unpack(">I", self._recv(4))[0]
                        reason = self._recv(rlen).decode("utf-8", "replace")
                    except Exception:
                        pass
                raise VNCError("VNC 认证失败（密码错误或服务端密码超过 8 位/含非 ASCII 字符）" + (f": {reason}" if reason else ""))

        # ClientInit: shared=1
        self._send(b"\x01")
        # ServerInit
        self.width, self.height = struct.unpack(">HH", self._recv(4))
        self.pixfmt = self._recv(16)
        namelen = struct.unpack(">I", self._recv(4))[0]
        self.name = self._recv(namelen).decode("utf-8", "replace")
        self.fb = bytearray(self.width * self.height * 4)
        # 请求服务端按 32bpp little-endian RGBX 输出
        pixfmt = struct.pack(">BBBBHHHBBB3x", 32, 24, 0, 1, 255, 255, 255, 0, 8, 16)
        self._send(b"\x00\x00\x00\x00" + pixfmt)          # SetPixelFormat
        self._send(struct.pack(">BBHii", 2, 0, 2, 0, 1))  # SetEncodings: Raw, CopyRect
        self.sock.settimeout(3)

    # ---- 输入 ----
    def key(self, keysym, down):
        self._send(struct.pack(">BB2xI", 4, 1 if down else 0, keysym))

    def pointer(self, buttons, x, y):
        self._send(struct.pack(">BBHH", 5, buttons, max(0, x), max(0, y)))

    def request_update(self, incremental=1):
        self._send(struct.pack(">BBHHHH", 3, incremental, 0, 0, self.width, self.height))

    # ---- 接收循环 ----
    def loop(self, frames, stop_event):
        self.request_update(0)
        w, h = self.width, self.height
        while not stop_event.is_set():
            try:
                msg = self._recv(1)[0]
            except (socket.timeout, TimeoutError):
                continue
            if msg == 0:  # FramebufferUpdate
                self._recv(1)
                nrects = struct.unpack(">H", self._recv(2))[0]
                dirty = False
                for _ in range(nrects):
                    rx, ry, rw, rh, enc = struct.unpack(">HHHHi", self._recv(12))
                    if enc == self.RAW:
                        data = self._recv(rw * rh * 4)
                        row = rw * 4
                        for line in range(rh):
                            dst = ((ry + line) * w + rx) * 4
                            self.fb[dst:dst + row] = data[line * row:(line + 1) * row]
                        dirty = True
                    elif enc == self.COPYRECT:
                        sx, sy = struct.unpack(">HH", self._recv(4))
                        row = rw * 4
                        rows = [bytes(self.fb[((sy + line) * w + sx) * 4:((sy + line) * w + sx) * 4 + row])
                                for line in range(rh)]
                        for line, rbytes in enumerate(rows):
                            dst = ((ry + line) * w + rx) * 4
                            self.fb[dst:dst + row] = rbytes
                        dirty = True
                    else:
                        raise VNCError(f"收到未协商的编码 {enc}")
                if dirty:
                    try:
                        frames.put_nowait(bytes(self.fb))
                    except queue.Full:
                        try:
                            frames.get_nowait()
                        except queue.Empty:
                            pass
                        frames.put_nowait(bytes(self.fb))
                self.request_update(1)
            elif msg == 1:  # SetColourMapEntries
                self._recv(1)
                ncolors = struct.unpack(">HH", self._recv(4))[0]
                self._recv(ncolors * 6)
            elif msg == 2:  # Bell
                pass
            elif msg == 3:  # ServerCutText
                self._recv(3)
                length = struct.unpack(">I", self._recv(4))[0]
                self._recv(length)
            else:
                raise VNCError(f"未知的服务端消息类型 {msg}")

    def close(self):
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass


# --------------------------------------------------------------------------
# 图形界面
# --------------------------------------------------------------------------
_KEYSYM = {
    "Return": 0xFF0D, "BackSpace": 0xFF08, "Tab": 0xFF09, "Escape": 0xFF1B,
    "Delete": 0xFFFF, "Home": 0xFF50, "End": 0xFF57, "Prior": 0xFF55,
    "Next": 0xFF56, "Insert": 0xFF63, "Left": 0xFF51, "Up": 0xFF52,
    "Right": 0xFF53, "Down": 0xFF54, "Shift_L": 0xFFE1, "Shift_R": 0xFFE2,
    "Control_L": 0xFFE3, "Control_R": 0xFFE4, "Alt_L": 0xFFE9, "Alt_R": 0xFFEA,
    "Super_L": 0xFFEB, "Super_R": 0xFFEC, "Caps_Lock": 0xFFE5, "Num_Lock": 0xFF7F,
    "Print": 0xFF61, "Pause": 0xFF13, "Menu": 0xFF67, "space": 0x20,
    "exclam": 0x21, "quotedbl": 0x22, "numbersign": 0x23, "dollar": 0x24,
    "percent": 0x25, "ampersand": 0x26, "apostrophe": 0x27, "parenleft": 0x28,
    "parenright": 0x29, "asterisk": 0x2A, "plus": 0x2B, "comma": 0x2C,
    "minus": 0x2D, "period": 0x2E, "slash": 0x2F, "colon": 0x3A,
    "semicolon": 0x3B, "less": 0x3C, "equal": 0x3D, "greater": 0x3E,
    "question": 0x3F, "at": 0x40, "bracketleft": 0x5B, "backslash": 0x5C,
    "bracketright": 0x5D, "asciicircum": 0x5E, "underscore": 0x5F,
    "grave": 0x60, "braceleft": 0x7B, "bar": 0x7C, "braceright": 0x7D,
    "asciitilde": 0x7E,
}
for _i in range(1, 13):
    _KEYSYM[f"F{_i}"] = 0xFFBD + _i


def keysym_of(ev):
    if ev.keysym in _KEYSYM:
        return _KEYSYM[ev.keysym]
    if ev.char and 32 <= ord(ev.char) <= 126:
        return ord(ev.char)
    if len(ev.keysym) == 1:
        return ord(ev.keysym)
    return None


class VNCViewer:
    def __init__(self, conn):
        import tkinter as tk
        from PIL import Image, ImageTk

        self.tk, self.Image, self.ImageTk = tk, Image, ImageTk
        self.conn = conn
        self.root = tk.Tk()
        self.root.title(f"vnc-lite - {conn.host}:{conn.port} - {conn.name or 'VNC'}")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        vw, vh = min(conn.width, sw - 120), min(conn.height, sh - 160)
        self.canvas = tk.Canvas(self.root, width=vw, height=vh, bg="black",
                                highlightthickness=0, takefocus=1)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)
        if conn.width > sw - 120:
            xs = tk.Scrollbar(self.root, orient="horizontal", command=self.canvas.xview)
            xs.grid(row=1, column=0, sticky="ew")
            self.canvas.configure(xscrollcommand=xs.set)
        if conn.height > sh - 160:
            ys = tk.Scrollbar(self.root, orient="vertical", command=self.canvas.yview)
            ys.grid(row=0, column=1, sticky="ns")
            self.canvas.configure(yscrollcommand=ys.set)
        self.canvas.configure(scrollregion=(0, 0, conn.width, conn.height))

        self.photo = None
        self.image_id = self.canvas.create_image(0, 0, anchor="nw")
        self.buttons = 0
        self.frames = queue.Queue(maxsize=2)
        self.stop_event = threading.Event()

        c = self.canvas
        c.bind("<KeyPress>", lambda e: self._key(e, True))
        c.bind("<KeyRelease>", lambda e: self._key(e, False))
        c.bind("<Motion>", self._pointer)
        c.bind("<ButtonPress-1>", lambda e: self._button(e, 1, True))
        c.bind("<ButtonRelease-1>", lambda e: self._button(e, 1, False))
        c.bind("<ButtonPress-2>", lambda e: self._button(e, 2, True))
        c.bind("<ButtonRelease-2>", lambda e: self._button(e, 2, False))
        c.bind("<ButtonPress-3>", lambda e: self._button(e, 4, True))
        c.bind("<ButtonRelease-3>", lambda e: self._button(e, 4, False))
        c.bind("<MouseWheel>", self._wheel)
        c.bind("<Button-4>", lambda e: self._send_wheel(e, 8))
        c.bind("<Button-5>", lambda e: self._send_wheel(e, 16))
        c.bind("<FocusIn>", lambda e: None)
        c.focus_set()

        self.thread = threading.Thread(target=self._reader, daemon=True)
        self.thread.start()
        self.root.after(10, self._poll)
        self.root.mainloop()

    def _reader(self):
        try:
            self.conn.loop(self.frames, self.stop_event)
        except Exception as exc:  # 网络中断/协议错误
            if not self.stop_event.is_set():
                self.error = exc
                try:
                    self.root.after(0, lambda: self.root.title(f"vnc-lite - 已断开: {exc}"))
                except Exception:
                    pass

    def _poll(self):
        if self.stop_event.is_set():
            return
        try:
            fb = self.frames.get_nowait()
        except queue.Empty:
            fb = None
        if fb is not None:
            img = self.Image.frombytes("RGB", (self.conn.width, self.conn.height), fb, "raw", "RGBX")
            self.photo = self.ImageTk.PhotoImage(img)
            self.canvas.itemconfigure(self.image_id, image=self.photo)
        self.root.after(15, self._poll)

    # 坐标换算（考虑滚动）
    def _pos(self, ev):
        return int(self.canvas.canvasx(ev.x)), int(self.canvas.canvasy(ev.y))

    def _key(self, ev, down):
        ks = keysym_of(ev)
        if ks is not None:
            try:
                self.conn.key(ks, down)
            except OSError:
                pass

    def _pointer(self, ev):
        x, y = self._pos(ev)
        try:
            self.conn.pointer(self.buttons, x, y)
        except OSError:
            pass

    def _button(self, ev, bit, down):
        x, y = self._pos(ev)
        if down:
            self.buttons |= bit
        else:
            self.buttons &= ~bit
        try:
            self.conn.pointer(self.buttons, x, y)
        except OSError:
            pass

    def _wheel(self, ev):
        bit = 8 if ev.delta > 0 else 16
        self._send_wheel(ev, bit)

    def _send_wheel(self, ev, bit):
        x, y = self._pos(ev)
        try:
            self.conn.pointer(bit, x, y)
            self.conn.pointer(self.buttons, x, y)
        except OSError:
            pass

    def close(self):
        self.stop_event.set()
        self.conn.close()
        try:
            self.root.destroy()
        except Exception:
            pass


# --------------------------------------------------------------------------
def parse_target(target):
    if "::" in target:  # host::port（RealVNC 风格）
        host, port = target.split("::", 1)
        return host, int(port or 5900)
    if ":" in target:
        host, port = target.rsplit(":", 1)
        try:
            return host, int(port)
        except ValueError:
            pass
    return target, 5900


def probe(host, port):
    conn = VNCConnection(host, port)
    try:
        banner = conn._recv(12)
        minor = int(banner[8:11])
        conn._send(b"RFB 003.008\n" if minor >= 8 else banner)
        if minor >= 7:
            n = conn._recv(1)[0]
            types = list(conn._recv(n)) if n else []
        else:
            types = [struct.unpack(">I", conn._recv(4))[0]]
        names = {1: "None", 2: "VNC password", 16: "Tight", 18: "TLS", 19: "VeNCrypt", 0: "Invalid"}
        print(f"目标: {host}:{port}")
        print(f"协议: {banner.decode().strip()}")
        print("认证方式: " + ", ".join(f"{t}({names.get(t, '未知')})" for t in types))
    finally:
        conn.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description="vnc_lite - 免费极简 VNC 客户端")
    parser.add_argument("target", nargs="?", help="host[:port]，如 192.168.237.170:5900")
    parser.add_argument("-p", "--password", help="VNC 密码（最多 8 个 ASCII 字符）")
    parser.add_argument("--probe", action="store_true", help="仅探测 VNC 服务")
    parser.add_argument("--selftest", action="store_true", help="校验内置 DES 实现")
    args = parser.parse_args(argv)

    if args.selftest:
        return _selftest()
    if not args.target:
        parser.print_help()
        return 2
    host, port = parse_target(args.target)

    if args.probe:
        probe(host, port)
        return 0

    password = args.password
    if password is None:
        password = getpass.getpass(f"{host}:{port} 的 VNC 密码: ")

    conn = VNCConnection(host, port)
    try:
        conn.handshake(password)
    except Exception as exc:
        conn.close()
        print(f"连接失败: {exc}", file=sys.stderr)
        return 1
    print(f"已连接 {host}:{port}  {conn.width}x{conn.height}  \"{conn.name}\"")
    try:
        VNCViewer(conn)
    except ModuleNotFoundError as exc:
        conn.close()
        print(f"缺少依赖: {exc}. 请使用带 tkinter 和 Pillow 的 Python（例如 Anaconda）。", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
