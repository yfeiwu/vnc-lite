#!/usr/bin/env python3
"""vnc_lite.py - 轻量级免费 VNC 客户端（RFB 3.7 / 3.8，VNC 密码认证，ZRLE/CopyRect/Raw）

依赖：Python 3.9+、tkinter、Pillow
用法：
    python vnc_lite.py                                   # 启动登录界面（记住登录信息，可一键登录）
    python vnc_lite.py 192.168.237.170:5900              # 直接连接（命令行方式）
    python vnc_lite.py 192.168.237.170:5900 -p Kylin123
    python vnc_lite.py 192.168.237.170:5900 --probe     # 只探测服务与认证方式
    python vnc_lite.py --selftest                        # 校验内置 DES
"""
import argparse
import base64
import getpass
import json
import os
import queue
import socket
import struct
import sys
import threading
import time
import zlib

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
    RAW, COPYRECT, ZRLE = 0, 1, 16
    LED_STATE = -261          # 伪编码：服务端推送 Scroll/Num/Caps 锁定状态

    def __init__(self, host, port=5900, timeout=10, zrle=True):
        self.host, self.port = host, port
        self.want_zrle = zrle
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        self._send_lock = threading.Lock()
        self.width = self.height = 0
        self.name = ""
        self.fb = bytearray()
        self.pixfmt = None
        # ZRLE 在整个连接中共用一条 zlib 流
        self._zdec = zlib.decompressobj()
        self._zbuf = bytearray()
        # 剪贴板（ServerCutText）与 LED 状态，读取线程写入，界面线程轮询
        self.remote_clipboard = None
        self.clipboard_seq = 0
        self.led_state = 0
        self.led_seq = 0
        self.encoding_stats = {}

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
        # 按偏好从高到低：ZRLE（压缩）> CopyRect（块复制）> Raw（未压缩），LED 状态为伪编码
        encodings = [self.ZRLE, self.COPYRECT, self.RAW] if self.want_zrle else [self.COPYRECT, self.RAW]
        encodings.append(self.LED_STATE)
        self._send(struct.pack(f">BBH{len(encodings)}i", 2, 0, len(encodings), *encodings))
        self.sock.settimeout(3)

    # ---- 输入 ----
    def key(self, keysym, down):
        self._send(struct.pack(">BB2xI", 4, 1 if down else 0, keysym))

    def pointer(self, buttons, x, y):
        self._send(struct.pack(">BBHH", 5, buttons, max(0, x), max(0, y)))

    def request_update(self, incremental=1):
        self._send(struct.pack(">BBHHHH", 3, incremental, 0, 0, self.width, self.height))

    def cut_text(self, text):
        """ClientCutText：把本机剪贴板文本以 UTF-8 发送给远程（不支持非文本内容）。"""
        data = text.encode("utf-8", "replace")
        self._send(struct.pack(">B3xI", 6, len(data)) + data)

    # ---- ZRLE 解码 ----
    def _decode_zrle(self, rx, ry, rw, rh):
        """解码 ZRLE 矩形：64×64 tile，子模式为 Raw/纯色/打包调色板/Plain RLE/调色板 RLE。"""
        if rx < 0 or ry < 0 or rw < 0 or rh < 0 or rx + rw > self.width or ry + rh > self.height:
            raise VNCError(f"ZRLE 矩形越界: ({rx},{ry}) {rw}x{rh}")
        if rw == 0 or rh == 0:
            return
        length = struct.unpack(">I", self._recv(4))[0]
        if length > 64 * 1024 * 1024:
            raise VNCError(f"ZRLE 数据块异常: {length} 字节")
        comp = self._recv(length)
        try:
            if comp:
                self._zbuf += self._zdec.decompress(comp)
        except zlib.error as exc:
            raise VNCError(f"ZRLE 解压失败: {exc}") from exc
        data = self._zbuf
        n = len(data)
        pos = 0

        def need(k):
            nonlocal pos
            end = pos + k
            if end > n:
                raise VNCError("ZRLE 数据不完整")
            chunk = data[pos:end]
            pos = end
            return chunk

        def cpixel():
            nonlocal pos
            # 32bpp depth 24 little-endian：CPIXEL 为 3 字节 RGB
            p = pos
            if p + 3 > n:
                raise VNCError("ZRLE 数据不完整")
            pos = p + 3
            return bytes((data[p], data[p + 1], data[p + 2], 0))

        W = self.width
        fb = self.fb
        for ty in range(0, rh, 64):
            th = min(64, rh - ty)
            for tx in range(0, rw, 64):
                tw = min(64, rw - tx)
                area = tw * th
                mode = data[pos] if pos < n else -1
                if mode < 0:
                    raise VNCError("ZRLE 数据不完整")
                pos += 1
                rle = bool(mode & 128)
                pal_size = mode & 127
                palette = [cpixel() for _ in range(pal_size)]

                if not rle:
                    if pal_size == 0:              # 原始像素
                        raw = need(area * 3)
                        tile = bytearray(area * 4)
                        tile[0::4] = raw[0::3]
                        tile[1::4] = raw[1::3]
                        tile[2::4] = raw[2::3]
                    elif pal_size == 1:            # 纯色 tile
                        tile = palette[0] * area
                    else:                          # 打包调色板
                        bpp = 8 if pal_size > 16 else 4 if pal_size > 4 else 2 if pal_size > 2 else 1
                        per_byte = 8 // bpp
                        # 预计算 256 种字节对应的像素块，避免逐像素 Python 循环
                        lut = []
                        for byte in range(256):
                            if bpp == 8 and byte >= pal_size:
                                lut.append(None)
                                continue
                            chunk = bytearray()
                            for i in range(per_byte):
                                idx = (byte >> (8 - bpp * (i + 1))) & ((1 << bpp) - 1)
                                if idx >= pal_size:
                                    chunk = None
                                    break
                                chunk += palette[idx]
                            lut.append(bytes(chunk) if chunk is not None else None)
                        tile = bytearray()
                        extend = tile.extend
                        row_len = tw * 4
                        nbytes = (tw * bpp + 7) // 8
                        for _row in range(th):
                            row_start = len(tile)
                            for byte in need(nbytes):
                                chunk = lut[byte]
                                if chunk is None:
                                    raise VNCError("ZRLE 调色板索引越界")
                                extend(chunk)
                            del tile[row_start + row_len:]
                elif pal_size == 0:                # Plain RLE
                    tile = bytearray()
                    extend = tile.extend
                    count = 0
                    while count < area:
                        pix = cpixel()
                        run = 1
                        while True:
                            b = need(1)[0]
                            run += b
                            if b != 255:
                                break
                        if count + run > area:
                            raise VNCError("ZRLE RLE 长度越界")
                        extend(pix * run)
                        count += run
                else:                              # 调色板 RLE
                    tile = bytearray()
                    extend = tile.extend
                    count = 0
                    while count < area:
                        idx = need(1)[0]
                        run = 1
                        if idx & 128:
                            while True:
                                b = need(1)[0]
                                run += b
                                if b != 255:
                                    break
                        idx &= 127
                        if idx >= pal_size:
                            raise VNCError("ZRLE 调色板索引越界")
                        if count + run > area:
                            raise VNCError("ZRLE RLE 长度越界")
                        extend(palette[idx] * run)
                        count += run

                row_bytes = tw * 4
                for row in range(th):
                    dst = ((ry + ty + row) * W + rx + tx) * 4
                    fb[dst:dst + row_bytes] = tile[row * row_bytes:(row + 1) * row_bytes]

        if pos:
            del data[:pos]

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
                    self.encoding_stats[enc] = self.encoding_stats.get(enc, 0) + 1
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
                    elif enc == self.ZRLE:
                        self._decode_zrle(rx, ry, rw, rh)
                        dirty = True
                    elif enc == self.LED_STATE:
                        # 伪编码：x=y=0, height=0, width 为锁定状态位掩码（bit0 滚动、bit1 数字、bit2 大写）
                        self.led_state = rw
                        self.led_seq += 1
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
            elif msg == 3:  # ServerCutText：远程剪贴板文本，交给界面线程写入本机剪贴板
                self._recv(3)
                length = struct.unpack(">I", self._recv(4))[0]
                raw = self._recv(length)
                try:
                    text = raw.decode("utf-8")
                except UnicodeDecodeError:
                    text = raw.decode("latin-1")
                if text != self.remote_clipboard:
                    self.remote_clipboard = text
                    self.clipboard_seq += 1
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
for _i in range(10):
    _KEYSYM[f"KP_{_i}"] = 0xFFB0 + _i
_KEYSYM.update({
    "KP_Enter": 0xFF8D, "KP_Multiply": 0xFFAA, "KP_Add": 0xFFAB,
    "KP_Separator": 0xFFAC, "KP_Subtract": 0xFFAD, "KP_Decimal": 0xFFAE,
    "KP_Divide": 0xFFAF, "KP_Begin": 0xFF9C, "KP_Equal": 0xFFBD,
})


def disable_local_ime():
    """Windows 下关闭本进程的输入法上下文，按键原样透传给远程（中文输入交由远程桌面自己的输入法）。"""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.imm32.ImmDisableIME(0)
    except Exception:
        pass


def keysym_of(ev):
    if ev.keysym in _KEYSYM:
        return _KEYSYM[ev.keysym]
    if ev.char and 32 <= ord(ev.char) <= 126:
        return ord(ev.char)
    if len(ev.keysym) == 1:
        return ord(ev.keysym)
    return None


class VNCViewer:
    BG = "#f3f4f6"
    FG = "#111827"
    MUTED = "#6b7280"
    ACCENT_BG = "#dbeafe"
    ACCENT_FG = "#1d4ed8"
    RED = "#dc2626"
    GREEN = "#16a34a"

    # 发送指令预设：依次按下修饰键与主键，再逆序释放
    COMBOS = [
        ("Ctrl+Alt+Del（任务管理器 / 注销）", [0xFFE3, 0xFFE9, 0xFFFF]),
        ("Ctrl+Alt+Backspace（重启图形会话）", [0xFFE3, 0xFFE9, 0xFF08]),
        ("Ctrl+Alt+T（打开终端）", [0xFFE3, 0xFFE9, 0x0074]),
        ("Ctrl+Alt+L（锁屏）", [0xFFE3, 0xFFE9, 0x006C]),
        ("Alt+F2（运行命令）", [0xFFE9, 0xFFBF]),
        ("Super（开始菜单）", [0xFFEB]),
    ]

    def __init__(self, conn):
        import tkinter as tk
        from PIL import Image, ImageTk

        self.tk, self.Image, self.ImageTk = tk, Image, ImageTk
        self.conn = conn
        self.fb_w, self.fb_h = conn.width, conn.height
        self._pil = None
        self.photo = None
        self.scale = 1.0
        self.fit_mode = True
        self.fullscreen = False
        self.offset_x = self.offset_y = 0
        self.buttons = 0
        self._pressed_keys = set()
        self.frames = queue.Queue(maxsize=2)
        self.stop_event = threading.Event()
        self._redraw_job = None
        self._font = ("Microsoft YaHei UI", 9) if sys.platform == "win32" else None
        self._disconnected = None
        self._led_seen = 0
        self.clipboard_enabled = True
        self._clip_seen = 0
        self._clip_known = None
        self._clip_job = None
        # 全屏时工具栏自动吸顶：鼠标移到屏幕顶部边缘时显示，移开后隐藏
        self._fs_bar_visible = False
        self._fs_hover_job = None
        self._fs_show_edge = 6

        disable_local_ime()
        self.root = root = tk.Tk()
        root.title(f"vnc-lite - {conn.host}:{conn.port} - {conn.name or 'VNC'}")
        root.configure(bg=self.BG)
        root.protocol("WM_DELETE_WINDOW", self.close)

        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        win_w = max(760, min(conn.width, int(sw * 0.82)))
        win_h = max(520, min(conn.height, int(sh * 0.78)))
        root.geometry(f"{win_w}x{win_h}+{max(0, (sw - win_w) // 2)}+{max(0, (sh - win_h) // 2)}")
        root.minsize(640, 420)

        self._build_toolbar()
        self._build_canvas()

        root.bind_all("<KeyPress>", lambda e: self._key(e, True))
        root.bind_all("<KeyRelease>", lambda e: self._key(e, False))
        root.bind("<FocusOut>", self._on_focus_out)
        root.bind("<Configure>", self._on_root_configure)

        self.thread = threading.Thread(target=self._reader, daemon=True)
        self.thread.start()
        root.after(10, self._poll)
        self._clip_job = root.after(250, self._clipboard_tick)
        self.canvas.focus_set()
        root.mainloop()

    # ------------------------------------------------------------------ UI
    def _fk(self):
        return {"font": self._font} if self._font else {}

    def _make_btn(self, parent, text, command, **kw):
        opts = dict(text=text, command=command, relief="flat", bd=0,
                    bg=self.BG, fg=self.FG, activebackground="#e5e7eb",
                    activeforeground=self.FG, cursor="hand2", padx=8, pady=4,
                    takefocus=0, highlightthickness=0)
        if self._font:
            opts["font"] = self._font
        opts.update(kw)
        return self.tk.Button(parent, **opts)

    def _build_toolbar(self):
        tk = self.tk
        bar = tk.Frame(self.root, bg=self.BG, height=38, highlightthickness=0)
        bar.grid(row=0, column=0, columnspan=2, sticky="ew")
        bar.grid_propagate(False)
        self.bar = bar

        left = tk.Frame(bar, bg=self.BG)
        left.pack(side="left", padx=10)
        self.dot = tk.Label(left, text="●", fg=self.GREEN, bg=self.BG, **self._fk())
        self.dot.pack(side="left", padx=(0, 6))
        self.status = tk.Label(
            left,
            text=f"已连接 · {self.conn.host}:{self.conn.port} · {self.fb_w}×{self.fb_h}",
            fg=self.FG, bg=self.BG, **self._fk())
        self.status.pack(side="left")

        right = tk.Frame(bar, bg=self.BG)
        right.pack(side="right", padx=6)

        self.close_btn = self._make_btn(right, "关闭", self.close, fg=self.RED)
        self.close_btn.pack(side="right", padx=(2, 0))

        self.send_btn = tk.Menubutton(
            right, text="发送指令 ▾", indicatoron=0, relief="flat", bd=0,
            bg=self.BG, fg=self.FG, activebackground="#e5e7eb",
            activeforeground=self.FG, cursor="hand2", padx=8, pady=4,
            takefocus=0, highlightthickness=0, **self._fk())
        self.menu = tk.Menu(self.send_btn, tearoff=0, **self._fk())
        for label, keys in self.COMBOS:
            self.menu.add_command(label=label, command=lambda ks=keys: self._send_combo(ks))
        self.menu.add_separator()
        self.clip_var = tk.BooleanVar(value=self.clipboard_enabled)
        self.menu.add_checkbutton(label="自动同步剪贴板（双向）", variable=self.clip_var,
                                  command=self._toggle_clipboard)
        self.menu.add_command(label="发送本机剪贴板到远程", command=self._push_clipboard)
        self.menu.add_separator()
        self.menu.add_command(label="F11 切换全屏 / Esc 退出全屏", state="disabled")
        self.send_btn.configure(menu=self.menu)
        self.send_btn.pack(side="right", padx=2)

        self.fs_btn = self._make_btn(right, "全屏", self._toggle_fullscreen)
        self.fs_btn.pack(side="right", padx=2)

        self.max_btn = self._make_btn(right, "最大化", self._toggle_maximize)
        self.max_btn.pack(side="right", padx=2)

        self._make_btn(right, "＋", lambda: self._zoom(1.25)).pack(side="right", padx=1)
        self.zoom_label = tk.Label(right, text="100%", width=5, bg=self.BG,
                                   fg=self.MUTED, cursor="hand2", **self._fk())
        self.zoom_label.pack(side="right")
        self.zoom_label.bind("<Button-1>", self._zoom_reset)
        self._make_btn(right, "－", lambda: self._zoom(0.8)).pack(side="right", padx=1)
        self.fit_btn = self._make_btn(right, "适应窗口", self._set_fit,
                                      bg=self.ACCENT_BG, fg=self.ACCENT_FG)
        self.fit_btn.pack(side="right", padx=2)
        self.desktop_btn = self._make_btn(right, "适应桌面", self._fit_desktop)
        self.desktop_btn.pack(side="right", padx=2)

    def _build_canvas(self):
        tk = self.tk
        self.canvas = tk.Canvas(self.root, bg="black", highlightthickness=0, takefocus=1)
        self.canvas.grid(row=1, column=0, sticky="nsew")
        self.root.rowconfigure(1, weight=1)
        self.root.columnconfigure(0, weight=1)

        self.vscroll = tk.Scrollbar(self.root, orient="vertical", command=self.canvas.yview)
        self.vscroll.grid(row=1, column=1, sticky="ns")
        self.hscroll = tk.Scrollbar(self.root, orient="horizontal", command=self.canvas.xview)
        self.hscroll.grid(row=2, column=0, sticky="ew")
        self.canvas.configure(yscrollcommand=self.vscroll.set, xscrollcommand=self.hscroll.set)
        self.vscroll.grid_remove()
        self.hscroll.grid_remove()

        self.image_id = self.canvas.create_image(0, 0, anchor="nw")

        c = self.canvas
        c.bind("<Configure>", self._on_canvas_configure)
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

    # -------------------------------------------------------------- 状态与重绘
    def _reader(self):
        try:
            self.conn.loop(self.frames, self.stop_event)
        except Exception as exc:  # 网络中断 / 协议错误
            if not self.stop_event.is_set():
                try:
                    self.root.after(0, lambda: self._on_disconnect(exc))
                except Exception:
                    pass

    def _on_disconnect(self, exc):
        if self.stop_event.is_set():
            return
        self._disconnected = str(exc)
        self._render_status()

    def _render_status(self):
        """状态栏：连接信息 + 远程 Caps/Num/Scroll 锁定状态（服务端推送 LEDState 时显示）。"""
        if self._disconnected is not None:
            self.dot.configure(fg=self.RED)
            self.status.configure(text=f"已断开 · {self._disconnected}")
            return
        bits = self.conn.led_state
        leds = [name for bit, name in ((4, "大写"), (2, "数字"), (1, "滚动")) if bits & bit]
        text = f"已连接 · {self.conn.host}:{self.conn.port} · {self.fb_w}×{self.fb_h}"
        if leds:
            text += " · " + "/".join(leds)
        self.status.configure(text=text)

    # -------------------------------------------------------------- 剪贴板同步
    def _clipboard_tick(self):
        if self.stop_event.is_set():
            return
        try:
            self._sync_clipboard()
        except Exception:
            pass
        if not self.stop_event.is_set():
            self._clip_job = self.root.after(250, self._clipboard_tick)

    def _sync_clipboard(self):
        conn = self.conn
        if not self.clipboard_enabled:
            return
        if conn.clipboard_seq != self._clip_seen:
            self._clip_seen = conn.clipboard_seq
            text = conn.remote_clipboard or ""
            if text != self._clip_known:
                self._clip_known = text
                try:
                    self.root.clipboard_clear()
                    if text:
                        self.root.clipboard_append(text)
                    self.root.update_idletasks()
                except Exception:
                    pass
        if self._clip_known is None:
            # 首次只记录本机现有剪贴板，不主动覆盖远程剪贴板
            try:
                self._clip_known = self.root.clipboard_get() or ""
            except Exception:
                self._clip_known = ""
        try:
            local = self.root.clipboard_get()
        except Exception:
            local = ""
        if local and local != self._clip_known:
            self._clip_known = local
            try:
                conn.cut_text(local)
            except OSError:
                pass

    def _toggle_clipboard(self):
        self.clipboard_enabled = bool(self.clip_var.get())
        self.canvas.focus_set()

    def _push_clipboard(self):
        try:
            text = self.root.clipboard_get()
        except Exception:
            text = ""
        if not text:
            try:
                self.root.bell()
            except Exception:
                pass
            self.canvas.focus_set()
            return
        self._clip_known = text
        try:
            self.conn.cut_text(text)
        except OSError:
            pass
        self.canvas.focus_set()

    def _poll(self):
        if self.stop_event.is_set():
            return
        if self.conn.led_seq != self._led_seen:
            self._led_seen = self.conn.led_seq
            self._render_status()
        try:
            fb = self.frames.get_nowait()
        except queue.Empty:
            fb = None
        if fb is not None:
            self._pil = self.Image.frombytes(
                "RGB", (self.fb_w, self.fb_h), fb, "raw", "RGBX")
            self._redraw()
        self.root.after(15, self._poll)

    def _on_canvas_configure(self, _ev=None):
        if self.fit_mode and self._pil is not None:
            if self._redraw_job is not None:
                self.root.after_cancel(self._redraw_job)
            self._redraw_job = self.root.after(25, self._redraw_safe)

    def _redraw_safe(self):
        self._redraw_job = None
        self._redraw()

    def _redraw(self):
        if self._pil is None:
            return
        w, h = self.fb_w, self.fb_h
        if self.fit_mode:
            cw = max(1, self.canvas.winfo_width())
            ch = max(1, self.canvas.winfo_height())
            self.scale = min(cw / w, ch / h)
            dw, dh = max(1, round(w * self.scale)), max(1, round(h * self.scale))
            self.offset_x = (cw - dw) // 2
            self.offset_y = (ch - dh) // 2
            self.canvas.configure(scrollregion=(0, 0, cw, ch))
        else:
            dw, dh = max(1, round(w * self.scale)), max(1, round(h * self.scale))
            self.offset_x = self.offset_y = 0
            self.canvas.configure(scrollregion=(0, 0, dw, dh))

        img = self._pil if (dw, dh) == (w, h) else self._pil.resize((dw, dh), self.Image.BILINEAR)
        self.photo = self.ImageTk.PhotoImage(img)
        self.canvas.itemconfigure(self.image_id, image=self.photo)
        self.canvas.coords(self.image_id, self.offset_x, self.offset_y)
        self.zoom_label.configure(text=f"{round(self.scale * 100)}%")

    # -------------------------------------------------------------- 工具栏动作
    def _style_fit_button(self, active):
        self.fit_btn.configure(bg=self.ACCENT_BG if active else self.BG,
                               fg=self.ACCENT_FG if active else self.FG)

    def _show_scrollbars(self, show):
        if show:
            self.vscroll.grid()
            self.hscroll.grid()
        else:
            self.vscroll.grid_remove()
            self.hscroll.grid_remove()

    def _work_area(self):
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        if sys.platform == "win32":
            try:
                import ctypes
                from ctypes import wintypes
                rect = wintypes.RECT()
                if ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(rect), 0):
                    return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top
            except Exception:
                pass
        return 0, 0, sw, sh

    def _fit_desktop(self):
        """适应桌面：按远程桌面宽高比调整窗口为合适大小；本机放不下时等比缩小，保持完整画面且不留黑边。"""
        if self.fullscreen:
            self._toggle_fullscreen()
        try:
            if self.root.state() == "zoomed":
                self.root.state("normal")
                self.max_btn.configure(text="最大化")
        except Exception:
            pass
        self.fit_mode = False
        self._style_fit_button(False)
        self.root.update_idletasks()

        deco_w = max(0, self.root.winfo_rootx() - self.root.winfo_x())
        deco_h = max(0, self.root.winfo_rooty() - self.root.winfo_y())
        wx, wy, ww, wh = self._work_area()
        bar_h = max(1, self.bar.winfo_height())
        margin = 24
        avail_w = max(320, ww - deco_w - margin * 2)
        avail_h = max(240, wh - deco_h - bar_h - margin * 2)
        if self.fb_w <= avail_w and self.fb_h <= avail_h:
            scale = 1.0
        else:
            scale = max(0.05, min(avail_w / self.fb_w, avail_h / self.fb_h))
        canvas_w = max(1, round(self.fb_w * scale))
        canvas_h = max(1, round(self.fb_h * scale))
        client_w = canvas_w
        client_h = canvas_h + bar_h
        outer_w, outer_h = client_w + deco_w, client_h + deco_h
        x = wx + max(0, (ww - outer_w) // 2)
        y = wy + max(0, (wh - outer_h) // 2)
        self.scale = scale
        self._show_scrollbars(False)
        # 纵向/小分辨率远程桌面可能比默认最小窗口更窄，临时放宽最小尺寸约束以免破坏宽高比
        self.root.minsize(min(640, client_w), min(420, client_h))
        self.root.geometry(f"{client_w}x{client_h}+{x}+{y}")
        self.root.update_idletasks()
        self.scale = min(canvas_w / self.fb_w, canvas_h / self.fb_h)
        self._redraw()
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)
        self.canvas.focus_set()

    def _set_fit(self):
        self.fit_mode = True
        self._style_fit_button(True)
        self._show_scrollbars(False)
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)
        self._redraw()
        self.canvas.focus_set()

    def _zoom(self, factor):
        if self._pil is None:
            return
        cw = max(1, self.canvas.winfo_width())
        ch = max(1, self.canvas.winfo_height())
        cx = (self.canvas.canvasx(cw / 2) - self.offset_x) / self.scale
        cy = (self.canvas.canvasy(ch / 2) - self.offset_y) / self.scale
        self.fit_mode = False
        self._style_fit_button(False)
        self.scale = max(0.2, min(4.0, self.scale * factor))
        self._show_scrollbars(True)
        self._redraw()
        self.root.update_idletasks()
        dw = max(1, self.fb_w * self.scale)
        dh = max(1, self.fb_h * self.scale)
        self.canvas.xview_moveto(max(0.0, (cx * self.scale - self.canvas.winfo_width() / 2) / dw))
        self.canvas.yview_moveto(max(0.0, (cy * self.scale - self.canvas.winfo_height() / 2) / dh))
        self.canvas.focus_set()

    def _zoom_reset(self, _ev=None):
        if self._pil is None:
            return
        self.fit_mode = False
        self._style_fit_button(False)
        self.scale = 1.0
        self._show_scrollbars(True)
        self._redraw()
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)
        self.canvas.focus_set()

    def _toggle_maximize(self):
        try:
            if self.root.state() == "zoomed":
                self.root.state("normal")
                self.max_btn.configure(text="最大化")
            else:
                self.root.state("zoomed")
                self.max_btn.configure(text="还原")
        except Exception:
            pass
        self.canvas.focus_set()

    def _toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        try:
            self.root.attributes("-fullscreen", self.fullscreen)
        except Exception:
            pass
        if self.fullscreen:
            self.bar.place_forget()
            self.bar.grid_remove()
            self._fs_bar_visible = False
            self.fs_btn.configure(text="退出全屏")
            self._schedule_fs_hover()
        else:
            self._stop_fs_hover()
            self.bar.place_forget()
            self.bar.grid()
            self._fs_bar_visible = False
            self.fs_btn.configure(text="全屏")
        self.canvas.focus_set()

    # ------------------------------------------------------ 全屏工具栏自动吸顶
    def _schedule_fs_hover(self):
        if self._fs_hover_job is None and self.fullscreen:
            self._fs_hover_job = self.root.after(60, self._fs_hover_tick)

    def _stop_fs_hover(self):
        if self._fs_hover_job is not None:
            try:
                self.root.after_cancel(self._fs_hover_job)
            except Exception:
                pass
            self._fs_hover_job = None

    def _fs_hover_tick(self):
        self._fs_hover_job = None
        if not self.fullscreen:
            return
        try:
            self._update_fs_bar()
        except Exception:
            pass
        self._schedule_fs_hover()

    def _fs_menu_open(self):
        try:
            return bool(self.menu.winfo_ismapped())
        except Exception:
            return False

    def _update_fs_bar(self):
        px, py = self.root.winfo_pointerxy()
        rx, ry = self.root.winfo_rootx(), self.root.winfo_rooty()
        rw = max(1, self.root.winfo_width())
        bar_h = self.bar.winfo_height() or self.bar.winfo_reqheight() or 38
        near_top = rx <= px <= rx + rw and ry <= py <= ry + self._fs_show_edge
        over_bar = self._fs_bar_visible and rx <= px <= rx + rw and ry <= py <= ry + bar_h
        keep_menu = self._fs_bar_visible and self._fs_menu_open()
        if near_top or over_bar or keep_menu:
            if not self._fs_bar_visible:
                self._show_fs_bar()
        elif self._fs_bar_visible:
            self._hide_fs_bar()

    def _show_fs_bar(self):
        self.bar.place(x=0, y=0, relwidth=1)
        self.bar.lift()
        self._fs_bar_visible = True

    def _hide_fs_bar(self):
        self.bar.place_forget()
        self._fs_bar_visible = False

    def _on_root_configure(self, ev):
        if ev.widget is not self.root:
            return
        try:
            zoomed = self.root.state() == "zoomed"
        except Exception:
            zoomed = False
        want = "还原" if zoomed else "最大化"
        if self.max_btn.cget("text") != want:
            self.max_btn.configure(text=want)

    def _send_combo(self, keysyms):
        try:
            for k in keysyms:
                self.conn.key(k, True)
                time.sleep(0.03)
            for k in reversed(keysyms):
                self.conn.key(k, False)
                time.sleep(0.02)
        except OSError:
            pass
        self.canvas.focus_set()

    # -------------------------------------------------------------- 输入转发
    def _pos(self, ev):
        cx = self.canvas.canvasx(ev.x)
        cy = self.canvas.canvasy(ev.y)
        fx = int((cx - self.offset_x) / self.scale)
        fy = int((cy - self.offset_y) / self.scale)
        fx = 0 if fx < 0 else (self.fb_w - 1 if fx >= self.fb_w else fx)
        fy = 0 if fy < 0 else (self.fb_h - 1 if fy >= self.fb_h else fy)
        return fx, fy

    def _key(self, ev, down):
        if ev.keysym == "F11":
            if down:
                self._toggle_fullscreen()
            return
        if self.fullscreen and ev.keysym == "Escape":
            if down:
                self._toggle_fullscreen()
            return
        ks = keysym_of(ev)
        if ks is not None:
            if down:
                self._pressed_keys.add(ks)
            else:
                self._pressed_keys.discard(ks)
            try:
                self.conn.key(ks, down)
            except OSError:
                pass

    def _on_focus_out(self, ev):
        # 窗口失去焦点时释放仍按下的键，避免远程残留 Shift/Ctrl 等修饰键导致无法输入
        if ev.widget is self.root:
            self._release_all_keys()

    def _release_all_keys(self):
        for ks in list(self._pressed_keys):
            try:
                self.conn.key(ks, False)
            except OSError:
                pass
        self._pressed_keys.clear()

    def _pointer(self, ev):
        x, y = self._pos(ev)
        try:
            self.conn.pointer(self.buttons, x, y)
        except OSError:
            pass

    def _button(self, ev, bit, down):
        self.canvas.focus_set()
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


def default_password():
    """获取默认 VNC 密码：环境变量 VNC_PASSWORD > 同目录 .vnc-lite-password 文件。"""
    env = os.environ.get("VNC_PASSWORD")
    if env:
        return env
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    try:
        with open(os.path.join(base, ".vnc-lite-password"), encoding="utf-8") as fh:
            pw = fh.readline().strip()
        if pw:
            return pw
    except OSError:
        pass
    return None


# --------------------------------------------------------------------------
# 登录界面与已保存的连接
# --------------------------------------------------------------------------
def config_path():
    """已保存连接的配置文件路径，可用环境变量 VNC_LITE_CONFIG 覆盖。"""
    return os.environ.get("VNC_LITE_CONFIG") or os.path.join(os.path.expanduser("~"), ".vnc-lite.json")


def load_profiles():
    """读取已保存的连接。密码仅做 Base64 编码（不是加密），请勿在共享电脑上保存密码。"""
    try:
        with open(config_path(), encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return []
    items = data.get("profiles", []) if isinstance(data, dict) else []
    profiles = []
    for item in items:
        if not isinstance(item, dict):
            continue
        host = str(item.get("host", "")).strip()
        if not host:
            continue
        try:
            port = int(item.get("port", 5900))
        except (TypeError, ValueError):
            port = 5900
        password = ""
        raw = item.get("password")
        if isinstance(raw, str) and raw:
            try:
                password = base64.b64decode(raw.encode("ascii")).decode("utf-8", "ignore")
            except Exception:
                password = ""
        profiles.append({"host": host, "port": port, "password": password})
    return profiles


def save_profiles(profiles):
    path = config_path()
    payload = {
        "version": 1,
        "profiles": [
            {
                "host": p["host"],
                "port": p["port"],
                "password": base64.b64encode(p["password"].encode("utf-8")).decode("ascii")
                if p.get("password") else "",
            }
            for p in profiles[:20]
        ],
    }
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    except OSError:
        pass


def remember_profile(host, port, password):
    profiles = [p for p in load_profiles() if not (p["host"] == host and p["port"] == port)]
    profiles.insert(0, {"host": host, "port": port, "password": password or ""})
    save_profiles(profiles)


def forget_profile(host, port):
    save_profiles([p for p in load_profiles() if not (p["host"] == host and p["port"] == port)])


class LoginWindow:
    """启动登录界面：输入主机/IP、端口与密码登录；勾选“记住登录信息”后下次可一键登录。"""

    BG = "#f3f4f6"
    CARD = "#ffffff"
    FG = "#111827"
    MUTED = "#6b7280"
    BORDER = "#e5e7eb"
    INPUT_BORDER = "#d1d5db"
    ACCENT_BG = "#1d4ed8"
    ACCENT_FG = "#ffffff"
    ACCENT_ACTIVE = "#1e40af"
    RED = "#dc2626"
    WARN = "#b45309"

    def __init__(self):
        import tkinter as tk

        self.tk = tk
        self.conn = None
        self._busy = False
        self._queue = queue.Queue()
        if sys.platform == "win32":
            self._font = ("Microsoft YaHei UI", 9)
            self._font_small = ("Microsoft YaHei UI", 8)
            self._font_bold = ("Microsoft YaHei UI", 10, "bold")
            self._font_title = ("Microsoft YaHei UI", 16, "bold")
        else:
            self._font = self._font_small = self._font_bold = self._font_title = "TkDefaultFont"

        root = self.root = tk.Tk()
        root.title("vnc-lite - 登录")
        root.configure(bg=self.BG)
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self._cancel)
        root.bind("<Escape>", lambda e: self._cancel())

        self.host_var = tk.StringVar()
        self.port_var = tk.StringVar(value="5900")
        self.pw_var = tk.StringVar()
        self.remember_var = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="")

        wrap = tk.Frame(root, bg=self.BG, padx=20, pady=16)
        wrap.pack(fill="both", expand=True)

        # 标题区
        head = tk.Frame(wrap, bg=self.BG)
        head.pack(fill="x", pady=(0, 12))
        tk.Label(head, text="vnc-lite", bg=self.BG, fg=self.FG, font=self._font_title).pack(anchor="w")
        tk.Label(head, text="轻量 VNC 客户端 · 输入主机与密码登录，或点击已保存的连接一键登录",
                 bg=self.BG, fg=self.MUTED, font=self._font).pack(anchor="w", pady=(2, 0))

        # 登录表单
        card = tk.Frame(wrap, bg=self.CARD, highlightbackground=self.BORDER,
                        highlightthickness=1, padx=16, pady=14)
        card.pack(fill="x")
        card.columnconfigure(1, weight=1)

        tk.Label(card, text="主机 / IP", bg=self.CARD, fg=self.FG, font=self._font,
                 width=9, anchor="w").grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.host_entry = tk.Entry(card, textvariable=self.host_var, font=self._font,
                                   relief="flat", highlightthickness=1,
                                   highlightbackground=self.INPUT_BORDER, highlightcolor=self.ACCENT_BG,
                                   bg="#ffffff", fg=self.FG, insertbackground=self.FG)
        self.host_entry.grid(row=0, column=1, sticky="ew", pady=(0, 8), padx=(0, 10), ipady=3)
        tk.Label(card, text="端口", bg=self.CARD, fg=self.MUTED, font=self._font).grid(
            row=0, column=2, sticky="w", pady=(0, 8), padx=(0, 6))
        self.port_entry = tk.Entry(card, textvariable=self.port_var, font=self._font, width=6,
                                   relief="flat", highlightthickness=1,
                                   highlightbackground=self.INPUT_BORDER, highlightcolor=self.ACCENT_BG,
                                   bg="#ffffff", fg=self.FG, insertbackground=self.FG)
        self.port_entry.grid(row=0, column=3, sticky="w", pady=(0, 8), ipady=3)

        tk.Label(card, text="密    码", bg=self.CARD, fg=self.FG, font=self._font,
                 width=9, anchor="w").grid(row=1, column=0, sticky="w", pady=(0, 4))
        self.pw_entry = tk.Entry(card, textvariable=self.pw_var, font=self._font, show="•",
                                 relief="flat", highlightthickness=1,
                                 highlightbackground=self.INPUT_BORDER, highlightcolor=self.ACCENT_BG,
                                 bg="#ffffff", fg=self.FG, insertbackground=self.FG)
        self.pw_entry.grid(row=1, column=1, sticky="ew", pady=(0, 4), padx=(0, 6), ipady=3)
        self.show_btn = tk.Button(card, text="显示", command=self._toggle_password, relief="flat", bd=0,
                                  bg=self.CARD, fg=self.MUTED, activebackground=self.BG,
                                  activeforeground=self.FG, cursor="hand2", padx=8, pady=3,
                                  takefocus=0, highlightthickness=0, font=self._font)
        self.show_btn.grid(row=1, column=2, columnspan=2, sticky="w", pady=(0, 4))

        tk.Label(card, text="VNC 密码最多 8 位 ASCII 字符（协议限制）；主机栏也可直接输入 192.168.1.50:5900",
                 bg=self.CARD, fg=self.MUTED, font=self._font_small).grid(
            row=2, column=0, columnspan=4, sticky="w", pady=(0, 6))

        tk.Checkbutton(card, text="记住登录信息（本机保存，下次一键登录）", variable=self.remember_var,
                       bg=self.CARD, activebackground=self.CARD, fg=self.FG, selectcolor=self.CARD,
                       font=self._font, highlightthickness=0, bd=0, anchor="w", cursor="hand2",
                       takefocus=0).grid(row=3, column=0, columnspan=4, sticky="w", pady=(0, 12))

        actions = tk.Frame(card, bg=self.CARD)
        actions.grid(row=4, column=0, columnspan=4, sticky="ew")
        self.connect_btn = tk.Button(actions, text="连接", command=self._connect, relief="flat", bd=0,
                                     bg=self.ACCENT_BG, fg=self.ACCENT_FG, activebackground=self.ACCENT_ACTIVE,
                                     activeforeground=self.ACCENT_FG, disabledforeground="#bfdbfe",
                                     cursor="hand2", padx=24, pady=6, font=self._font_bold,
                                     takefocus=0, highlightthickness=0)
        self.connect_btn.pack(side="left")
        self.status_label = tk.Label(actions, textvariable=self.status_var, bg=self.CARD, fg=self.MUTED,
                                     font=self._font, anchor="w", justify="left", wraplength=330)
        self.status_label.pack(side="left", padx=(12, 0))

        # 已保存的连接
        saved_head = tk.Frame(wrap, bg=self.BG)
        saved_head.pack(fill="x", pady=(14, 4))
        tk.Label(saved_head, text="已保存的连接", bg=self.BG, fg=self.FG, font=self._font_bold).pack(side="left")
        tk.Label(saved_head, text="点击「连接」或双击一键登录", bg=self.BG, fg=self.MUTED,
                 font=self._font_small).pack(side="right")

        self.saved_frame = tk.Frame(wrap, bg=self.BG)
        self.saved_frame.pack(fill="x")

        for entry in (self.host_entry, self.port_entry, self.pw_entry):
            entry.bind("<Return>", lambda e: self._connect())

        profiles = load_profiles()
        if profiles:
            first = profiles[0]
            self.host_var.set(first["host"])
            self.port_var.set(str(first["port"]))
            self.pw_var.set(first["password"])
        else:
            self.pw_var.set(default_password() or "")

        self._refresh_saved()
        self._autosize(center=True)
        (self.host_entry if not self.host_var.get() else self.pw_entry).focus_set()
        root.mainloop()

    # ------------------------------------------------------------------ 基础
    def _cancel(self):
        try:
            self.root.destroy()
        except Exception:
            pass

    def _toggle_password(self):
        hidden = bool(self.pw_entry.cget("show"))
        self.pw_entry.configure(show="" if hidden else "•")
        self.show_btn.configure(text="隐藏" if hidden else "显示")

    def _set_status(self, text, error=False):
        self.status_var.set(text)
        self.status_label.configure(fg=self.RED if error else self.MUTED)

    def _autosize(self, center=False):
        self.root.update_idletasks()
        width = 560
        height = max(320, self.root.winfo_reqheight())
        if center:
            x = max(0, (self.root.winfo_screenwidth() - width) // 2)
            y = max(0, (self.root.winfo_screenheight() - height) // 2)
            self.root.geometry(f"{width}x{height}+{x}+{y}")
        else:
            self.root.geometry(f"{width}x{height}")

    # ------------------------------------------------------------ 已保存连接
    def _refresh_saved(self):
        for child in self.saved_frame.winfo_children():
            child.destroy()
        profiles = load_profiles()
        if not profiles:
            self.tk.Label(self.saved_frame,
                          text="暂无已保存的连接。勾选「记住登录信息」并成功登录后，会自动保存在这里。",
                          bg=self.BG, fg=self.MUTED, font=self._font_small, anchor="w").pack(fill="x", pady=4)
            return
        for profile in profiles[:8]:
            self._build_saved_row(profile)

    def _build_saved_row(self, profile):
        tk = self.tk
        row = tk.Frame(self.saved_frame, bg=self.CARD, highlightbackground=self.BORDER,
                       highlightthickness=1, padx=10, pady=6)
        row.pack(fill="x", pady=3)
        addr = tk.Label(row, text=f"{profile['host']}:{profile['port']}", bg=self.CARD, fg=self.FG,
                        font=self._font_bold)
        addr.pack(side="left")
        has_pw = bool(profile["password"])
        tag = tk.Label(row, text="已保存密码" if has_pw else "需输入密码", bg=self.CARD,
                       fg=self.MUTED if has_pw else self.WARN, font=self._font_small)
        tag.pack(side="left", padx=(10, 0))

        del_btn = tk.Button(row, text="删除", command=lambda p=profile: self._delete_profile(p),
                            relief="flat", bd=0, bg=self.CARD, fg=self.MUTED, activebackground="#fee2e2",
                            activeforeground=self.RED, cursor="hand2", padx=8, pady=2,
                            takefocus=0, highlightthickness=0, font=self._font)
        del_btn.pack(side="right")
        conn_btn = tk.Button(row, text="连接", command=lambda p=profile: self._quick_connect(p),
                             relief="flat", bd=0, bg=self.ACCENT_BG, fg=self.ACCENT_FG,
                             activebackground=self.ACCENT_ACTIVE, activeforeground=self.ACCENT_FG,
                             cursor="hand2", padx=12, pady=2, takefocus=0, highlightthickness=0,
                             font=self._font)
        conn_btn.pack(side="right", padx=(0, 6))
        for widget in (row, addr, tag):
            widget.bind("<Double-Button-1>", lambda e, p=profile: self._quick_connect(p))

    def _delete_profile(self, profile):
        forget_profile(profile["host"], profile["port"])
        self._set_status(f"已删除保存的连接 {profile['host']}:{profile['port']}")
        self._refresh_saved()
        self._autosize()

    def _quick_connect(self, profile):
        if self._busy:
            return
        self.host_var.set(profile["host"])
        self.port_var.set(str(profile["port"]))
        self.pw_var.set(profile["password"])
        if not profile["password"]:
            self._set_status("该连接未保存密码，请输入密码后点击「连接」")
            self.pw_entry.focus_set()
            return
        self._start(profile["host"], profile["port"], profile["password"])

    # -------------------------------------------------------------- 连接流程
    def _connect(self):
        if self._busy:
            return
        raw = self.host_var.get().strip().replace(" ", "")
        if "://" in raw:
            raw = raw.split("://", 1)[1]
        raw = raw.rstrip("/")
        if not raw:
            self._set_status("请输入主机或 IP 地址", error=True)
            self.host_entry.focus_set()
            return
        host, port = parse_target(raw)
        if ":" not in raw:
            port_text = self.port_var.get().strip()
            if port_text:
                try:
                    port = int(port_text)
                except ValueError:
                    self._set_status("端口必须是数字，默认 5900", error=True)
                    self.port_entry.focus_set()
                    return
        if not host:
            self._set_status("主机或 IP 地址无效", error=True)
            self.host_entry.focus_set()
            return
        if not 1 <= port <= 65535:
            self._set_status("端口范围应为 1–65535", error=True)
            self.port_entry.focus_set()
            return
        password = self.pw_var.get()
        if not password:
            self._set_status("请输入 VNC 密码", error=True)
            self.pw_entry.focus_set()
            return
        self.host_var.set(host)
        self.port_var.set(str(port))
        self._start(host, port, password)

    def _start(self, host, port, password):
        self._busy = True
        self._set_status(f"正在连接 {host}:{port} …")
        self.connect_btn.configure(state="disabled", text="连接中…")
        threading.Thread(target=self._worker, args=(host, port, password), daemon=True).start()
        self.root.after(50, self._poll)

    def _worker(self, host, port, password):
        conn = None
        try:
            conn = VNCConnection(host, port)
            conn.handshake(password)
            self._queue.put(("ok", host, port, password, conn))
        except Exception as exc:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
            self._queue.put(("err", str(exc) or exc.__class__.__name__))

    def _poll(self):
        if not self._busy:
            return
        try:
            kind, *rest = self._queue.get_nowait()
        except queue.Empty:
            self.root.after(50, self._poll)
            return
        if kind == "ok":
            host, port, password, conn = rest
            if self.remember_var.get() and password:
                remember_profile(host, port, password)
            self._busy = False
            self.conn = conn
            try:
                self.root.destroy()
            except Exception:
                pass
            return
        self._busy = False
        self.connect_btn.configure(state="normal", text="连接")
        self._set_status("连接失败：" + rest[0], error=True)


def login_and_connect():
    """无参数启动时先显示登录界面，连接成功后再打开远程桌面窗口。"""
    try:
        dlg = LoginWindow()
    except ModuleNotFoundError as exc:
        print(f"缺少依赖: {exc}. 请使用带 tkinter 和 Pillow 的 Python（例如 Anaconda）。", file=sys.stderr)
        return 1
    conn = dlg.conn
    if conn is None:
        return 0
    print(f"已连接 {conn.host}:{conn.port}  {conn.width}x{conn.height}  \"{conn.name}\"", flush=True)
    try:
        VNCViewer(conn)
    except ModuleNotFoundError as exc:
        conn.close()
        print(f"缺少依赖: {exc}. 请使用带 tkinter 和 Pillow 的 Python（例如 Anaconda）。", file=sys.stderr)
        return 1
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="vnc_lite - 免费极简 VNC 客户端")
    parser.add_argument("target", nargs="?", help="host[:port]，如 192.168.237.170:5900；省略时显示登录界面")
    parser.add_argument("-p", "--password", help="VNC 密码（最多 8 个 ASCII 字符）")
    parser.add_argument("--probe", action="store_true", help="仅探测 VNC 服务")
    parser.add_argument("--selftest", action="store_true", help="校验内置 DES 实现")
    args = parser.parse_args(argv)

    if args.selftest:
        return _selftest()
    if args.probe:
        if not args.target:
            parser.print_help()
            return 2
        host, port = parse_target(args.target)
        probe(host, port)
        return 0
    if not args.target:
        return login_and_connect()
    host, port = parse_target(args.target)

    password = args.password or default_password()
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
