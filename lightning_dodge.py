"""Thunder Plains lightning-dodge helper for Final Fantasy X on PC.

Watches a patch of the screen. When that patch flashes white, it taps a key.
Python 3 only, no extra packages.

    py -3 lightning_dodge.py
"""

from __future__ import annotations

import ctypes
import json
import math
import sys
import threading
import time
import traceback
import winsound
from ctypes import wintypes
from pathlib import Path


def set_dpi_aware() -> None:
    """Match the game's physical pixels. Must run before any window is created."""
    try:
        fn = ctypes.WinDLL("user32", use_last_error=True).SetProcessDpiAwarenessContext
        fn.restype = wintypes.BOOL
        fn.argtypes = [ctypes.c_void_p]
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2
        if fn(ctypes.c_void_p(-4)):
            return
    except (AttributeError, OSError):
        pass
    try:
        shcore = ctypes.WinDLL("shcore", use_last_error=True)
        shcore.SetProcessDpiAwareness.argtypes = [ctypes.c_int]
        shcore.SetProcessDpiAwareness.restype = ctypes.HRESULT
        shcore.SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        ctypes.WinDLL("user32").SetProcessDPIAware()


set_dpi_aware()

import tkinter as tk
from tkinter import messagebox


user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32

SRCCOPY = 0x00CC0020
BI_RGB = 0
DIB_RGB_COLORS = 0
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
MAPVK_VK_TO_VSC = 0
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
MOD_NOREPEAT = 0x4000
VK_F8 = 0x77
VK_F9 = 0x78
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
SM_CXSCREEN = 0
SM_CYSCREEN = 1
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79
HOTKEY_ARM = 1
HOTKEY_RESET = 2

HERE = Path(__file__).resolve().parent
SETTINGS_PATH = HERE / "settings.json"

BG = "#101218"
PANEL = "#1b1e2a"
FG = "#f4f1e8"
MUTED = "#9aa0b4"
GOLD = "#f0c84a"
GREEN = "#6ee7a8"
RED = "#ff8b7a"
INK = "#1a1404"


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [
        ("bmiHeader", BITMAPINFOHEADER),
        ("bmiColors", wintypes.DWORD * 3),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("ki", KEYBDINPUT),
        ("mi", MOUSEINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", wintypes.DWORD),
        ("ii", INPUT_UNION),
    ]


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", wintypes.WPARAM),
        ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD),
        ("pt", POINT),
    ]


def bind_win32() -> None:
    user32.GetDC.argtypes = [wintypes.HWND]
    user32.GetDC.restype = wintypes.HDC
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    user32.ReleaseDC.restype = ctypes.c_int
    user32.GetSystemMetrics.argtypes = [ctypes.c_int]
    user32.GetSystemMetrics.restype = ctypes.c_int
    user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
    user32.SendInput.restype = wintypes.UINT
    user32.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
    user32.MapVirtualKeyW.restype = wintypes.UINT
    user32.VkKeyScanW.argtypes = [wintypes.WCHAR]
    user32.VkKeyScanW.restype = ctypes.c_short
    user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
    user32.RegisterHotKey.restype = wintypes.BOOL
    user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.UnregisterHotKey.restype = wintypes.BOOL
    user32.GetMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
    user32.GetMessageW.restype = ctypes.c_int
    user32.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
    user32.TranslateMessage.restype = wintypes.BOOL
    user32.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]
    user32.DispatchMessageW.restype = ctypes.c_ssize_t
    user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.PostThreadMessageW.restype = wintypes.BOOL
    user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
    user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
    user32.SetWindowPos.argtypes = [
        wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, wintypes.UINT,
    ]
    user32.SetWindowPos.restype = wintypes.BOOL
    user32.SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.DWORD, wintypes.BYTE, wintypes.DWORD]
    user32.SetLayeredWindowAttributes.restype = wintypes.BOOL

    gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi32.CreateCompatibleDC.restype = wintypes.HDC
    gdi32.DeleteDC.argtypes = [wintypes.HDC]
    gdi32.DeleteDC.restype = wintypes.BOOL
    gdi32.CreateDIBSection.argtypes = [
        wintypes.HDC,
        ctypes.POINTER(BITMAPINFO),
        wintypes.UINT,
        ctypes.POINTER(ctypes.c_void_p),
        wintypes.HANDLE,
        wintypes.DWORD,
    ]
    gdi32.CreateDIBSection.restype = wintypes.HBITMAP
    gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    gdi32.SelectObject.restype = wintypes.HGDIOBJ
    gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    gdi32.DeleteObject.restype = wintypes.BOOL
    gdi32.BitBlt.argtypes = [
        wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD,
    ]
    gdi32.BitBlt.restype = wintypes.BOOL
    gdi32.CreateRectRgn.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    gdi32.CreateRectRgn.restype = wintypes.HRGN
    gdi32.CombineRgn.argtypes = [wintypes.HRGN, wintypes.HRGN, wintypes.HRGN, ctypes.c_int]
    gdi32.CombineRgn.restype = ctypes.c_int
    user32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HRGN, wintypes.BOOL]
    user32.SetWindowRgn.restype = ctypes.c_int

    kernel32.GetCurrentThreadId.argtypes = []
    kernel32.GetCurrentThreadId.restype = wintypes.DWORD


bind_win32()


class ScreenGrabber:
    """Reusable BitBlt of one rectangle. Create and use it on the same thread."""

    def __init__(self) -> None:
        self.hdc_screen = user32.GetDC(None)
        if not self.hdc_screen:
            raise OSError("GetDC failed")
        self.hdc_mem = gdi32.CreateCompatibleDC(self.hdc_screen)
        if not self.hdc_mem:
            user32.ReleaseDC(None, self.hdc_screen)
            raise OSError("CreateCompatibleDC failed")
        self.hbmp = None
        self.old_bmp = None
        self.bits = ctypes.c_void_p()
        self.w = 0
        self.h = 0
        self._bmi = BITMAPINFO()

    def grab(self, x: int, y: int, w: int, h: int) -> bytes:
        if w < 1 or h < 1:
            raise ValueError("sample patch is empty")
        if w != self.w or h != self.h:
            self._alloc(w, h)
        ok = gdi32.BitBlt(self.hdc_mem, 0, 0, w, h, self.hdc_screen, x, y, SRCCOPY)
        if not ok:
            err = ctypes.get_last_error()
            raise OSError(f"BitBlt failed ({err})")
        return ctypes.string_at(self.bits, w * h * 4)

    def _alloc(self, w: int, h: int) -> None:
        if self.hbmp and self.old_bmp:
            gdi32.SelectObject(self.hdc_mem, self.old_bmp)
            gdi32.DeleteObject(self.hbmp)
            self.hbmp = None
        header = self._bmi.bmiHeader
        header.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        header.biWidth = w
        header.biHeight = -h  # top-down so row 0 is the top of the patch
        header.biPlanes = 1
        header.biBitCount = 32
        header.biCompression = BI_RGB
        header.biSizeImage = 0
        self.bits = ctypes.c_void_p()
        self.hbmp = gdi32.CreateDIBSection(
            self.hdc_mem, ctypes.byref(self._bmi), DIB_RGB_COLORS, ctypes.byref(self.bits), None, 0
        )
        if not self.hbmp or not self.bits:
            raise OSError("CreateDIBSection failed")
        self.old_bmp = gdi32.SelectObject(self.hdc_mem, self.hbmp)
        self.w = w
        self.h = h

    def close(self) -> None:
        if self.hdc_mem and self.old_bmp:
            gdi32.SelectObject(self.hdc_mem, self.old_bmp)
        if self.hbmp:
            gdi32.DeleteObject(self.hbmp)
            self.hbmp = None
        if self.hdc_mem:
            gdi32.DeleteDC(self.hdc_mem)
            self.hdc_mem = None
        if self.hdc_screen:
            user32.ReleaseDC(None, self.hdc_screen)
            self.hdc_screen = None


def analyze(buf: bytes, width: int, height: int) -> tuple[float, float]:
    """Return mean luma (0-255) and the fraction of samples that are near-white."""
    step = max(1, (max(width, height) + 47) // 48)
    mv = memoryview(buf)
    stride = width * 4
    luma_sum = 0
    white = 0
    count = 0
    for y in range(0, height, step):
        row = y * stride
        for x in range(0, width, step):
            i = row + x * 4
            b = mv[i]
            g = mv[i + 1]
            r = mv[i + 2]
            luma_px = (r * 77 + g * 150 + b * 29) >> 8
            luma_sum += luma_px
            mx = r if r >= g else g
            mn = r if r <= g else g
            if b > mx:
                mx = b
            elif b < mn:
                mn = b
            # Bright and not strongly colored. White coverage 0 skips this gate.
            if luma_px >= 200 and mx - mn <= 60:
                white += 1
            count += 1
    if count == 0:
        return 0.0, 0.0
    return luma_sum / count, white / count


def preview_rgb(buf: bytes, width: int, height: int, max_edge: int = 168) -> tuple[int, int, bytes]:
    step = max(1, math.ceil(max(width, height) / max_edge))
    ow = (width + step - 1) // step
    oh = (height + step - 1) // step
    out = bytearray(ow * oh * 3)
    mv = memoryview(buf)
    stride = width * 4
    i = 0
    for y in range(0, height, step):
        row = y * stride
        for x in range(0, width, step):
            p = row + x * 4
            out[i] = mv[p + 2]
            out[i + 1] = mv[p + 1]
            out[i + 2] = mv[p]
            i += 3
    return ow, oh, bytes(out)


class FlashDetector:
    """Rising edge of a white flash. The bright frames after it do not count again."""

    def __init__(self) -> None:
        self.base_luma: float | None = None
        self.in_white = False
        self.cooldown_until = 0.0
        self.count = 0
        self.last_jump = 0.0

    def reset_baseline(self) -> None:
        self.base_luma = None
        self.in_white = False

    def update(
        self,
        luma: float,
        white: float,
        now: float,
        jump: float,
        level: float,
        white_min: float,
        cooldown: float,
    ) -> bool:
        if self.base_luma is None:
            self.base_luma = luma
            self.last_jump = 0.0
            return False
        self.last_jump = luma - self.base_luma
        in_white = luma >= level and white >= white_min
        triggered = (
            in_white
            and not self.in_white
            and self.last_jump >= jump
            and now >= self.cooldown_until
        )
        self.in_white = in_white
        if not in_white:
            self.base_luma = self.base_luma * 0.8 + luma * 0.2
        if triggered:
            self.cooldown_until = now + cooldown
            return True
        return False


def parse_key(text: str) -> int | None:
    text = text.strip()
    named = {
        "space": 0x20,
        "enter": 0x0D,
        "return": 0x0D,
        "tab": 0x09,
        "esc": 0x1B,
        "escape": 0x1B,
        "up": 0x26,
        "down": 0x28,
        "left": 0x25,
        "right": 0x27,
    }
    if text.lower() in named:
        return named[text.lower()]
    if len(text) != 1:
        return None
    if text.isalpha():
        text = text.lower()
    vk_state = user32.VkKeyScanW(text)
    if vk_state == -1:
        return None
    # High byte is the shift state. A dodge bind should be a key by itself.
    if vk_state & 0xFF00:
        return None
    return vk_state & 0xFF


def _key_event(vk: int, keyup: bool) -> INPUT:
    scan = user32.MapVirtualKeyW(vk, MAPVK_VK_TO_VSC)
    event = INPUT()
    event.type = INPUT_KEYBOARD
    event.ii.ki.wScan = scan
    event.ii.ki.dwFlags = KEYEVENTF_SCANCODE | (KEYEVENTF_KEYUP if keyup else 0)
    return event


def send_key(vk: int, keyup: bool) -> bool:
    event = _key_event(vk, keyup)
    # Scan code, not the virtual key. FFX reads the physical key.
    sent = user32.SendInput(1, ctypes.byref(event), ctypes.sizeof(INPUT))
    return sent == 1


def default_region() -> tuple[int, int, int, int]:
    screen_w = user32.GetSystemMetrics(SM_CXSCREEN)
    screen_h = user32.GetSystemMetrics(SM_CYSCREEN)
    width, height = 160, 110
    x = max(0, (screen_w - width) // 2)
    y = max(0, (screen_h - height) // 2 - screen_h // 8)
    return x, y, width, height


def default_settings() -> dict:
    x, y, w, h = default_region()
    return {
        "x": x,
        "y": y,
        "w": w,
        "h": h,
        "jump": 40,
        "level": 170,
        "white_pct": 30,
        "cooldown_ms": 700,
        "delay_ms": 0,
        "key": "C",
        "beep": True,
        "target": 200,
        "stop_at_target": True,
        "topmost": True,
        "show_marker": True,
        "count": 0,
        "win_x": 24,
        "win_y": 24,
    }


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def load_settings() -> dict:
    cfg = default_settings()
    try:
        saved = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return cfg
    if not isinstance(saved, dict):
        return cfg
    cfg.update({k: saved[k] for k in cfg if k in saved})
    cfg["x"] = int(cfg["x"])
    cfg["y"] = int(cfg["y"])
    cfg["w"] = int(clamp(int(cfg["w"]), 16, 800))
    cfg["h"] = int(clamp(int(cfg["h"]), 16, 800))
    cfg["jump"] = int(clamp(float(cfg["jump"]), 10, 150))
    cfg["level"] = int(clamp(float(cfg["level"]), 80, 250))
    cfg["white_pct"] = int(clamp(float(cfg["white_pct"]), 0, 90))
    cfg["cooldown_ms"] = int(clamp(float(cfg["cooldown_ms"]), 300, 2000))
    cfg["delay_ms"] = int(clamp(float(cfg["delay_ms"]), 0, 80))
    cfg["target"] = int(clamp(float(cfg["target"]), 1, 999))
    cfg["count"] = int(clamp(float(cfg["count"]), 0, 9999))
    cfg["key"] = str(cfg["key"])[:12] or "C"
    if parse_key(cfg["key"]) is None:
        cfg["key"] = "C"
    for flag in ("beep", "stop_at_target", "topmost", "show_marker"):
        cfg[flag] = bool(cfg[flag])
    return cfg


def save_settings(cfg: dict) -> None:
    data = {key: cfg[key] for key in default_settings() if key in cfg}
    path = SETTINGS_PATH
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(path)


class RegionPicker(tk.Toplevel):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        self.result: tuple[int, int, int, int] | None = None
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.28)
        self.configure(bg="black")
        vx = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
        vy = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
        vw = user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
        vh = user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)
        if vw <= 0 or vh <= 0:
            vx, vy = 0, 0
            vw = user32.GetSystemMetrics(SM_CXSCREEN)
            vh = user32.GetSystemMetrics(SM_CYSCREEN)
        self.origin = (vx, vy)
        self.geometry(f"{vw}x{vh}{vx:+d}{vy:+d}")
        self.canvas = tk.Canvas(self, bg="black", highlightthickness=0, cursor="crosshair")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.create_text(
            vw // 2,
            48,
            text="Drag a box over open sky.  Esc cancels.",
            fill="#f0c84a",
            font=("Segoe UI", 22, "bold"),
        )
        self.start_xy: tuple[int, int] | None = None
        self.rect = None
        self.canvas.bind("<ButtonPress-1>", self._press)
        self.canvas.bind("<B1-Motion>", self._drag)
        self.canvas.bind("<ButtonRelease-1>", self._release)
        self.bind("<Escape>", lambda _e: self.destroy())
        self.after(50, self.focus_force)

    def _press(self, event: tk.Event) -> None:
        self.start_xy = (event.x, event.y)
        if self.rect is not None:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(
            event.x, event.y, event.x, event.y, outline="#f0c84a", width=3
        )

    def _drag(self, event: tk.Event) -> None:
        if self.start_xy and self.rect is not None:
            self.canvas.coords(self.rect, self.start_xy[0], self.start_xy[1], event.x, event.y)

    def _release(self, event: tk.Event) -> None:
        if not self.start_xy:
            return
        x1, x2 = sorted((self.start_xy[0], event.x))
        y1, y2 = sorted((self.start_xy[1], event.y))
        if x2 - x1 < 16 or y2 - y1 < 16:
            return
        ox, oy = self.origin
        self.result = (ox + x1, oy + y1, x2 - x1, y2 - y1)
        self.destroy()


class PatchMarker(tk.Toplevel):
    """Gold frame around the patch. The middle is a real hole, so capture sees the game."""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(bg=GOLD)
        self.thickness = 4
        self._clickthrough = False
        self.withdraw()

    def place_around(self, x: int, y: int, w: int, h: int) -> None:
        thickness = self.thickness
        width = w + thickness * 2
        height = h + thickness * 2
        self.geometry(f"{width}x{height}{x - thickness:+d}{y - thickness:+d}")
        self.deiconify()
        self.attributes("-topmost", True)
        self.update_idletasks()
        self._cut_hole(width, height)
        if not self._clickthrough:
            self._make_clickthrough()

    def _cut_hole(self, width: int, height: int) -> None:
        thickness = self.thickness
        outer = gdi32.CreateRectRgn(0, 0, width, height)
        inner = gdi32.CreateRectRgn(thickness, thickness, width - thickness, height - thickness)
        gdi32.CombineRgn(outer, outer, inner, 4)  # RGN_DIFF: keep the frame, drop the middle
        hwnd = wintypes.HWND(self.winfo_id())
        if not user32.SetWindowRgn(hwnd, outer, True):
            gdi32.DeleteObject(outer)
        gdi32.DeleteObject(inner)

    def _make_clickthrough(self) -> None:
        hwnd = wintypes.HWND(self.winfo_id())
        style = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
        style |= WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
        user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, style)
        # Layered is required for click-through. Alpha 255 keeps the frame visible.
        user32.SetLayeredWindowAttributes(hwnd, 0, 255, 0x02)
        user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, 0x0027 | 0x0010)
        self._clickthrough = True


class App:
    HOLD_MS = 40

    def __init__(self, root: tk.Tk, start_threads: bool = True) -> None:
        self.root = root
        self.cfg = load_settings()
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.hotkey_ready = threading.Event()
        self.hotkey_thread_id = 0
        self.hotkeys_ok = (False, False)
        self.closed = False
        self.key_held: int | None = None
        self.stats = {
            "luma": 0.0,
            "white": 0.0,
            "jump": 0.0,
            "count": self.cfg["count"],
            "loop_ms": 0.0,
            "status": "Starting the watcher.",
            "armed": False,
            "preview": None,
            "error": "",
        }
        self._photo = None
        self._last_preview_id = 0
        self._seen_preview_id = 0
        self._build()
        self._place_marker()
        if start_threads:
            self.worker = threading.Thread(target=self._watch_loop, name="watcher", daemon=True)
            self.hotkey_thread = threading.Thread(target=self._hotkey_loop, name="hotkeys", daemon=True)
            self.worker.start()
            self.hotkey_thread.start()
            self.root.after(50, self._poll)
        root.protocol("WM_DELETE_WINDOW", self.close)

    def _build(self) -> None:
        root = self.root
        root.title("FFX Lightning Dodge")
        root.configure(bg=BG)
        screen_h = user32.GetSystemMetrics(SM_CYSCREEN)
        height = min(820, max(560, screen_h - 120))
        root.geometry(f"460x{height}+{int(self.cfg['win_x'])}+{int(self.cfg['win_y'])}")
        root.minsize(420, 520)
        root.attributes("-topmost", bool(self.cfg["topmost"]))

        self._canvas = tk.Canvas(root, bg=BG, highlightthickness=0, bd=0)
        self._canvas.pack(side="left", fill="both", expand=True)
        scroll = tk.Scrollbar(root, command=self._canvas.yview)
        scroll.pack(side="right", fill="y")
        self._canvas.configure(yscrollcommand=scroll.set)
        outer = tk.Frame(self._canvas, bg=BG, padx=16, pady=10)
        self._outer_id = self._canvas.create_window((0, 0), window=outer, anchor="nw")
        outer.bind("<Configure>", lambda _e: self._canvas.configure(scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>", lambda e: self._canvas.itemconfigure(self._outer_id, width=e.width))
        self._canvas.bind("<Enter>", lambda _e: self._canvas.bind_all("<MouseWheel>", self._on_mousewheel))
        self._canvas.bind("<Leave>", lambda _e: self._canvas.unbind_all("<MouseWheel>"))

        tk.Label(outer, text="LIGHTNING DODGE", bg=BG, fg=GOLD, font=("Segoe UI", 16, "bold")).pack(anchor="w")
        tk.Label(
            outer, text="Final Fantasy X  ·  Thunder Plains",
            bg=BG, fg=MUTED, font=("Segoe UI", 10),
        ).pack(anchor="w")

        self.count_var = tk.StringVar(value=str(self.cfg["count"]))
        self.count_label = tk.Label(
            outer, textvariable=self.count_var, bg=BG, fg=FG, font=("Segoe UI", 48, "bold")
        )
        self.count_label.pack(anchor="w")
        self.target_caption = tk.Label(outer, text="", bg=BG, fg=MUTED, font=("Segoe UI", 10))
        self.target_caption.pack(anchor="w")

        self.bar = tk.Canvas(outer, height=10, bg=PANEL, highlightthickness=0)
        self.bar.pack(fill="x", pady=(8, 2))
        self.bar.create_rectangle(0, 0, 0, 10, fill=GOLD, width=0, tags="fill")

        meters = tk.Frame(outer, bg=BG)
        meters.pack(fill="x")
        self.luma_var = tk.StringVar(value="Brightness  —")
        self.white_var = tk.StringVar(value="White  —")
        self.jump_var = tk.StringVar(value="Jump  —")
        for var in (self.luma_var, self.white_var, self.jump_var):
            tk.Label(meters, textvariable=var, bg=BG, fg=FG, font=("Segoe UI", 10)).pack(side="left", padx=(0, 14))

        self.preview_label = tk.Label(outer, bg=PANEL, fg=MUTED, text="Patch preview", font=("Segoe UI", 9))
        self.preview_label.pack(anchor="w", pady=(8, 4))

        self.patch_var = tk.StringVar()
        tk.Label(outer, textvariable=self.patch_var, bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
        self._refresh_patch_label()

        actions = tk.Frame(outer, bg=BG)
        actions.pack(fill="x", pady=(6, 6))
        self._button(actions, "Drag a new patch", self.pick_region).pack(side="left")
        self._button(actions, "Test key in 3s", self.test_key).pack(side="left", padx=(8, 0))

        form = tk.Frame(outer, bg=BG)
        form.pack(fill="x", pady=(0, 8))
        tk.Label(form, text="Dodge key", bg=BG, fg=FG, font=("Segoe UI", 10)).pack(side="left")
        self.key_var = tk.StringVar(value=self.cfg["key"])
        key_entry = tk.Entry(
            form, textvariable=self.key_var, width=6, bg=PANEL, fg=FG,
            insertbackground=FG, relief="flat", font=("Segoe UI", 12, "bold"), justify="center",
        )
        key_entry.pack(side="left", padx=(8, 16), ipady=2)
        key_entry.bind("<FocusOut>", lambda _e: self._apply_key())
        key_entry.bind("<Return>", lambda _e: self._apply_key())
        tk.Label(form, text="Stop at", bg=BG, fg=FG, font=("Segoe UI", 10)).pack(side="left")
        self.target_var = tk.IntVar(value=self.cfg["target"])
        target = tk.Spinbox(
            form, from_=1, to=999, textvariable=self.target_var, width=5,
            bg=PANEL, fg=FG, buttonbackground=PANEL, relief="flat", font=("Segoe UI", 11),
            command=self._apply_target,
        )
        target.pack(side="left", padx=(8, 0))
        target.bind("<FocusOut>", lambda _e: self._apply_target())
        target.bind("<Return>", lambda _e: self._apply_target())

        buttons = tk.Frame(outer, bg=BG)
        buttons.pack(fill="x", pady=(2, 4))
        self.arm_button = self._button(buttons, "ARM    F8", self.toggle_arm, accent=True)
        self.arm_button.pack(side="left", fill="x", expand=True)
        self._button(buttons, "Reset    F9", self.reset_count).pack(side="left", padx=(8, 0))

        self.status_var = tk.StringVar(value="Idle. Click the game, then press F8.")
        tk.Label(
            outer, textvariable=self.status_var, bg=BG, fg=FG, font=("Segoe UI", 10),
            wraplength=400, justify="left",
        ).pack(anchor="w", pady=(6, 2))
        tk.Label(
            outer,
            text=(
                "Use windowed or borderless. F8 arms, F9 resets. "
                "If a bolt hits, the game streak resets, so reset this count too. "
                "The crater by the lightning tower is the usual spot."
            ),
            bg=BG, fg=MUTED, font=("Segoe UI", 9), wraplength=400, justify="left",
        ).pack(anchor="w")

        tk.Label(outer, text="TUNING", bg=BG, fg=GOLD, font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(12, 0))
        self.jump_scale = self._slider(outer, "Flash jump", 10, 150, self.cfg["jump"])
        self.level_scale = self._slider(outer, "Brightness the flash must reach", 80, 250, self.cfg["level"])
        self.white_scale = self._slider(outer, "White coverage (%)  —  0 takes any bright flash", 0, 90, self.cfg["white_pct"])
        self.cool_scale = self._slider(outer, "Quiet time after a tap (ms)", 300, 2000, self.cfg["cooldown_ms"])
        self.delay_scale = self._slider(outer, "Extra wait after the flash (ms)", 0, 80, self.cfg["delay_ms"])

        tune = tk.Frame(outer, bg=BG)
        tune.pack(fill="x", pady=(4, 2))
        self._button(tune, "Reset tuning", self.reset_tuning).pack(side="left")
        self.loop_var = tk.StringVar(value="")
        tk.Label(tune, textvariable=self.loop_var, bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(side="right")

        checks = tk.Frame(outer, bg=BG)
        checks.pack(fill="x", pady=(4, 2))
        self.beep_var = tk.BooleanVar(value=self.cfg["beep"])
        self.stop_var = tk.BooleanVar(value=self.cfg["stop_at_target"])
        self.top_var = tk.BooleanVar(value=self.cfg["topmost"])
        self.marker_var = tk.BooleanVar(value=self.cfg["show_marker"])
        options = (
            ("Beep on dodge", self.beep_var),
            ("Keep this window on top", self.top_var),
            ("Disarm at the stop count", self.stop_var),
            ("Show the gold outline", self.marker_var),
        )
        for index, (text, variable) in enumerate(options):
            self._check(checks, text, variable, self._apply_checks).grid(
                row=index // 2, column=index % 2, sticky="w", padx=(0, 12), pady=1
            )
        self._refresh_target_caption()

    def _on_mousewheel(self, event: tk.Event) -> None:
        self._canvas.yview_scroll(int(-event.delta / 120), "units")

    def _button(self, parent: tk.Misc, text: str, command, accent: bool = False) -> tk.Button:
        return tk.Button(
            parent, text=text, command=command, cursor="hand2",
            bg=GOLD if accent else PANEL, fg=INK if accent else FG,
            activebackground="#ffe08a" if accent else "#2a2e3d",
            activeforeground=INK if accent else FG,
            relief="flat", bd=0, padx=12, pady=8, font=("Segoe UI", 10, "bold"),
        )

    def _check(self, parent: tk.Misc, text: str, variable: tk.BooleanVar, command) -> tk.Checkbutton:
        return tk.Checkbutton(
            parent, text=text, variable=variable, command=command,
            bg=BG, fg=FG, selectcolor=PANEL, activebackground=BG, activeforeground=FG,
            font=("Segoe UI", 10),
        )

    def _slider(self, parent: tk.Misc, label: str, low: int, high: int, value: int) -> tk.Scale:
        head = tk.Frame(parent, bg=BG)
        head.pack(fill="x", pady=(7, 0))
        tk.Label(head, text=label, bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(side="left")
        reading = tk.Label(head, text=str(value), bg=BG, fg=FG, font=("Segoe UI", 9, "bold"))
        reading.pack(side="right")
        scale = tk.Scale(
            parent, from_=low, to=high, orient="horizontal", resolution=1,
            bg=BG, fg=FG, troughcolor="#343a4d", highlightthickness=0,
            activebackground=GOLD, sliderrelief="flat", bd=0, showvalue=False,
            width=12, sliderlength=18,
        )
        scale.set(value)
        scale.pack(fill="x")

        def on_move(raw: str) -> None:
            reading.configure(text=str(int(float(raw))))
            self._pull_sliders(save=False)

        scale.configure(command=on_move)
        scale.bind("<ButtonRelease-1>", lambda _e: self._pull_sliders(save=True))
        return scale

    def _refresh_patch_label(self) -> None:
        c = self.cfg
        self.patch_var.set(f"Patch  {c['x']}, {c['y']}   {c['w']}×{c['h']}")

    def _refresh_target_caption(self) -> None:
        self.target_caption.configure(text=f"presses     stop at {self.cfg['target']}")

    def _pull_sliders(self, save: bool) -> None:
        with self.lock:
            self.cfg["jump"] = int(self.jump_scale.get())
            self.cfg["level"] = int(self.level_scale.get())
            self.cfg["white_pct"] = int(self.white_scale.get())
            self.cfg["cooldown_ms"] = int(self.cool_scale.get())
            self.cfg["delay_ms"] = int(self.delay_scale.get())
        if save:
            self._save()

    def _apply_key(self) -> None:
        vk = parse_key(self.key_var.get())
        if vk is None:
            self.key_var.set(self.cfg["key"])
            self.status_var.set("Use one key with no Shift, Ctrl, or Alt. Letters, numbers, Space, or Enter.")
            return
        with self.lock:
            self.cfg["key"] = self.key_var.get().strip()[:12]
        self._save()

    def _apply_target(self) -> None:
        try:
            target = int(self.target_var.get())
        except (tk.TclError, ValueError):
            self.target_var.set(self.cfg["target"])
            return
        target = int(clamp(target, 1, 999))
        self.target_var.set(target)
        with self.lock:
            self.cfg["target"] = target
        self._refresh_target_caption()
        self._save()

    def _apply_checks(self) -> None:
        with self.lock:
            self.cfg["beep"] = bool(self.beep_var.get())
            self.cfg["stop_at_target"] = bool(self.stop_var.get())
            self.cfg["topmost"] = bool(self.top_var.get())
            self.cfg["show_marker"] = bool(self.marker_var.get())
        self.root.attributes("-topmost", bool(self.cfg["topmost"]))
        self._place_marker()
        self._save()

    def _save(self) -> None:
        with self.lock:
            data = dict(self.cfg)
        try:
            save_settings(data)
        except OSError as exc:
            if threading.current_thread() is threading.main_thread():
                self.status_var.set(f"Could not save settings. {exc}")

    def _place_marker(self) -> None:
        if not hasattr(self, "marker"):
            self.marker = PatchMarker(self.root)
        if self.cfg["show_marker"]:
            self.marker.place_around(self.cfg["x"], self.cfg["y"], self.cfg["w"], self.cfg["h"])
        else:
            self.marker.withdraw()

    def pick_region(self) -> None:
        with self.lock:
            self.cfg["paused"] = True
        # The watcher may already be mid-frame with the old flag. Let that frame finish.
        time.sleep(0.2)
        self.marker.withdraw()
        self.root.withdraw()
        picker = RegionPicker(self.root)
        self.root.wait_window(picker)
        self.root.deiconify()
        self.root.attributes("-topmost", bool(self.cfg["topmost"]))
        if picker.result:
            x, y, w, h = picker.result
            with self.lock:
                self.cfg["x"], self.cfg["y"], self.cfg["w"], self.cfg["h"] = x, y, w, h
            self._refresh_patch_label()
        with self.lock:
            self.cfg["baseline_reset"] = True
            self.cfg["paused"] = False
        self._save()
        self._place_marker()

    def toggle_arm(self) -> None:
        if parse_key(self.cfg["key"]) is None:
            self.status_var.set("Set the dodge key first.")
            return
        with self.lock:
            self.cfg["armed"] = not bool(self.cfg.get("armed"))
            armed = self.cfg["armed"]
            if armed:
                self.cfg["baseline_reset"] = True
        self._paint_arm(armed)

    def _paint_arm(self, armed: bool) -> None:
        if armed:
            self.arm_button.configure(text="DISARM    F8", bg=GREEN, activebackground="#b8ffd8")
        else:
            self.arm_button.configure(text="ARM    F8", bg=GOLD, activebackground="#ffe08a")

    def reset_count(self) -> None:
        with self.lock:
            self.cfg["count_reset"] = True
        self.count_var.set("0")
        self.count_label.configure(fg=FG)

    def reset_tuning(self) -> None:
        fresh = default_settings()
        for scale, key in (
            (self.jump_scale, "jump"),
            (self.level_scale, "level"),
            (self.white_scale, "white_pct"),
            (self.cool_scale, "cooldown_ms"),
            (self.delay_scale, "delay_ms"),
        ):
            scale.set(fresh[key])
        self._pull_sliders(save=True)
        self.status_var.set("Tuning is back to the starting values.")

    def test_key(self) -> None:
        self.status_var.set("Click the game. The dodge key fires in 3 seconds.")
        self.root.after(3000, self._fire_test_key)

    def _fire_test_key(self) -> None:
        vk = parse_key(self.cfg["key"])
        if vk is None:
            self.status_var.set("Set the dodge key first.")
            return
        if self._tap(vk, self.HOLD_MS):
            self.status_var.set(f"Tapped {self.cfg['key']}. If Tidus did not dodge, run the game and this tool with the same admin rights.")
        else:
            self.status_var.set("Windows blocked the key. Run the game and this tool with the same admin rights.")

    def _tap(self, vk: int, hold_ms: int) -> bool:
        self.key_held = vk
        try:
            if not send_key(vk, keyup=False):
                return False
            deadline = time.perf_counter() + hold_ms / 1000
            while time.perf_counter() < deadline and not self.stop_event.is_set():
                time.sleep(0.005)
            return True
        finally:
            send_key(vk, keyup=True)
            self.key_held = None

    def on_hotkey(self, hotkey_id: int) -> None:
        if hotkey_id == HOTKEY_ARM:
            self.toggle_arm()
        elif hotkey_id == HOTKEY_RESET:
            self.reset_count()

    def _hotkey_loop(self) -> None:
        self.hotkey_thread_id = kernel32.GetCurrentThreadId()
        ok_arm = bool(user32.RegisterHotKey(None, HOTKEY_ARM, MOD_NOREPEAT, VK_F8))
        ok_reset = bool(user32.RegisterHotKey(None, HOTKEY_RESET, MOD_NOREPEAT, VK_F9))
        self.hotkeys_ok = (ok_arm, ok_reset)
        self.hotkey_ready.set()
        msg = MSG()
        while not self.stop_event.is_set():
            ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if ret == 0 or ret == -1:
                break
            if msg.message == WM_HOTKEY:
                hotkey_id = int(msg.wParam)
                try:
                    self.root.after(0, lambda i=hotkey_id: self.on_hotkey(i))
                except RuntimeError:
                    break
            else:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        user32.UnregisterHotKey(None, HOTKEY_ARM)
        user32.UnregisterHotKey(None, HOTKEY_RESET)

    def _watch_loop(self) -> None:
        grabber = None
        detector = FlashDetector()
        detector.count = int(self.cfg["count"])
        last_preview = 0.0
        black_since: float | None = None
        dodge_note_until = 0.0
        try:
            grabber = ScreenGrabber()
            while not self.stop_event.is_set():
                started = time.perf_counter()
                with self.lock:
                    cfg = dict(self.cfg)
                    self.cfg["baseline_reset"] = False
                    self.cfg["count_reset"] = False
                if cfg.get("count_reset"):
                    detector.count = 0
                    with self.lock:
                        self.cfg["count"] = 0
                    self._save_count(0)
                if cfg.get("baseline_reset"):
                    detector.reset_baseline()
                if cfg.get("paused"):
                    time.sleep(0.05)
                    continue
                try:
                    frame = grabber.grab(cfg["x"], cfg["y"], cfg["w"], cfg["h"])
                    luma, white = analyze(frame, cfg["w"], cfg["h"])
                except (OSError, ValueError) as exc:
                    self._publish(status=f"Cannot see that patch. {exc}", error=str(exc), loop_ms=0)
                    time.sleep(0.2)
                    continue

                now = time.perf_counter()
                hit = detector.update(
                    luma,
                    white,
                    now,
                    jump=float(cfg["jump"]),
                    level=float(cfg["level"]),
                    white_min=float(cfg["white_pct"]) / 100,
                    cooldown=float(cfg["cooldown_ms"]) / 1000,
                )
                status = None
                reached = False
                if hit and cfg.get("armed"):
                    delay_ms = int(cfg["delay_ms"])
                    if delay_ms:
                        time.sleep(delay_ms / 1000)
                    vk = parse_key(str(cfg["key"]))
                    pressed = vk is not None and self._tap(vk, self.HOLD_MS)
                    if pressed:
                        detector.count += 1
                        reached = bool(cfg.get("stop_at_target")) and detector.count >= int(cfg["target"])
                        with self.lock:
                            self.cfg["count"] = detector.count
                            if reached:
                                self.cfg["armed"] = False
                        self._save_count(detector.count)
                        if cfg.get("beep"):
                            try:
                                winsound.PlaySound(
                                    "SystemAsterisk", winsound.SND_ALIAS | winsound.SND_ASYNC
                                )
                            except RuntimeError:
                                pass
                        if reached:
                            status = f"Reached {cfg['target']}. Disarmed. Claim the chest if the streak held."
                        else:
                            status = f"Dodged. Tapped {cfg['key']}.  {detector.count} presses."
                    else:
                        status = "Windows blocked the key. Run the game and this tool with the same admin rights."
                    dodge_note_until = time.perf_counter() + 1.2

                if status is None and now < dodge_note_until:
                    status = None  # keep the dodge line already on screen
                elif status is None and cfg.get("armed"):
                    if luma < 4:
                        black_since = black_since or now
                        if now - black_since > 1.5:
                            status = "The patch is black. Put the game in windowed or borderless mode."
                    else:
                        black_since = None
                        jump = detector.last_jump
                        need_jump = float(cfg["jump"])
                        need_white = float(cfg["white_pct"])
                        if jump >= need_jump * 0.55 or white >= 0.15:
                            status = (
                                f"Watching. Brightness {luma:.0f} (need {cfg['level']}), "
                                f"white {white * 100:.0f}% (need {need_white:.0f}%), "
                                f"jump {jump:+.0f} (need {need_jump:.0f})."
                            )
                        else:
                            status = f"Armed. Keep the game in front. Waiting for a white flash, then {cfg['key']}."
                elif status is None:
                    black_since = None
                    status = "Idle. Click the game, then press F8."

                preview = None
                preview_id = 0
                if now - last_preview > 0.1:
                    preview = preview_rgb(frame, cfg["w"], cfg["h"])
                    self._last_preview_id += 1
                    preview_id = self._last_preview_id
                    last_preview = now
                loop_ms = (time.perf_counter() - started) * 1000
                fields = {
                    "luma": luma,
                    "white": white,
                    "jump": detector.last_jump,
                    "count": detector.count,
                    "loop_ms": loop_ms,
                    "armed": bool(cfg.get("armed")) and not reached,
                }
                if status is not None:
                    fields["status"] = status
                if preview is not None:
                    fields["preview"] = preview
                    fields["preview_id"] = preview_id
                self._publish(**fields)

                elapsed = time.perf_counter() - started
                leftover = 0.005 - elapsed
                if leftover > 0:
                    time.sleep(leftover)
        except Exception:
            self._publish(status="The watcher crashed.", error=traceback.format_exc())
        finally:
            if self.key_held is not None:
                send_key(self.key_held, keyup=True)
                self.key_held = None
            if grabber is not None:
                grabber.close()

    def _save_count(self, count: int) -> None:
        with self.lock:
            self.cfg["count"] = count
        try:
            self._save()
        except Exception:
            pass

    def _publish(self, **fields) -> None:
        with self.lock:
            self.stats.update(fields)

    def _poll(self) -> None:
        if self.closed:
            return
        with self.lock:
            stats = dict(self.stats)
            armed = bool(self.cfg.get("armed"))
        self._paint_arm(armed)
        count = int(stats["count"])
        self.count_var.set(str(count))
        target = int(self.cfg["target"])
        self.count_label.configure(fg=GREEN if count >= target and count > 0 else FG)
        self.luma_var.set(f"Brightness  {stats['luma']:.0f}")
        self.white_var.set(f"White  {stats['white'] * 100:.0f}%")
        self.jump_var.set(f"Jump  {stats['jump']:+.0f}")
        loop_ms = float(stats["loop_ms"])
        self.loop_var.set(f"{loop_ms:.0f} ms loop" if loop_ms else "")
        if stats.get("status"):
            self.status_var.set(stats["status"])
        preview = stats.get("preview")
        preview_id = stats.get("preview_id", 0)
        if preview and preview_id != self._seen_preview_id:
            self._seen_preview_id = preview_id
            self._show_preview(preview)
        width = self.bar.winfo_width()
        if width > 1:
            fill = max(0, int(width * float(stats["luma"]) / 255))
            self.bar.coords("fill", 0, 0, fill, 10)
            self.bar.itemconfigure("fill", fill=GOLD if float(stats["white"]) < 0.5 else GREEN)
        self.root.after(50, self._poll)

    def _show_preview(self, preview: tuple[int, int, bytes]) -> None:
        ow, oh, rgb = preview
        header = f"P6 {ow} {oh} 255\n".encode("ascii")
        try:
            image = tk.PhotoImage(data=header + rgb, format="PPM")
        except tk.TclError:
            return
        self._photo = image
        self.preview_label.configure(image=image, text="", width=0, height=0)

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        self.stop_event.set()
        try:
            self.root.update_idletasks()
            self.cfg["win_x"] = self.root.winfo_x()
            self.cfg["win_y"] = self.root.winfo_y()
        except tk.TclError:
            pass
        with self.lock:
            self.cfg["armed"] = False
        try:
            self._save()
        except OSError:
            pass
        if self.hotkey_ready.is_set() and self.hotkey_thread_id:
            user32.PostThreadMessageW(self.hotkey_thread_id, WM_QUIT, 0, 0)
        self.root.destroy()


def run_self_test() -> None:
    errors: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(f"[{'ok' if ok else 'FAIL'}] {name} {detail}".rstrip())
        if not ok:
            errors.append(name)

    check("INPUT size", ctypes.sizeof(INPUT) == (40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28), str(ctypes.sizeof(INPUT)))
    check("MSG size", ctypes.sizeof(MSG) == (48 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28), str(ctypes.sizeof(MSG)))
    check("BITMAPINFOHEADER size", ctypes.sizeof(BITMAPINFOHEADER) == 40)

    white = bytes((255, 255, 255, 255)) * (32 * 32)
    luma, ratio = analyze(white, 32, 32)
    check("white frame", luma > 250 and ratio == 1.0, f"luma {luma:.1f} white {ratio:.2f}")

    black = bytes((0, 0, 0, 255)) * (32 * 32)
    luma, ratio = analyze(black, 32, 32)
    check("black frame", luma == 0 and ratio == 0, f"luma {luma:.1f}")

    orange = bytes((20, 80, 240, 255)) * (32 * 32)  # BGRA, so orange-red
    _luma, ratio = analyze(orange, 32, 32)
    check("orange is not white", ratio == 0, f"white {ratio:.2f}")

    detector = FlashDetector()
    args = dict(jump=40, level=170, white_min=0.45, cooldown=0.6)
    check("warmup", detector.update(50, 0.0, 0.0, **args) is False)
    check("dim drift", detector.update(60, 0.0, 0.05, **args) is False)
    first = detector.update(240, 0.95, 0.10, **args)
    if first:
        detector.count += 1
    check("flash counts", first is True and detector.count == 1)
    held = detector.update(245, 0.98, 0.14, **args)
    check("flash does not repeat", held is False and detector.count == 1)
    check("back to plains", detector.update(55, 0.0, 0.90, **args) is False)
    second = detector.update(235, 0.9, 1.00, **args)
    if second:
        detector.count += 1
    check("next bolt counts", second is True and detector.count == 2)
    colored = detector.update(230, 0.05, 2.00, **args)
    check("colored flash ignored", colored is False)

    slow = FlashDetector()
    fired = False
    luma_now = 30.0
    t = 0.0
    for _ in range(50):
        luma_now = min(160, luma_now + 3)
        t += 0.05
        if slow.update(luma_now, 0.0, t, **args):
            fired = True
    check("slow brightening ignored", not fired, f"ended at {luma_now:.0f} jump {slow.last_jump:.1f}")

    vk = parse_key("C")
    check("key C", vk == 0x43, str(vk))
    check("key c", parse_key("c") == 0x43)
    check("reject shift symbol", parse_key("!") is None)

    event = _key_event(0x43, keyup=False)
    check(
        "C scan code",
        event.ii.ki.wScan != 0 and event.ii.ki.dwFlags == KEYEVENTF_SCANCODE,
        hex(event.ii.ki.wScan),
    )

    grabber = ScreenGrabber()
    try:
        root = tk.Tk()
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.geometry("80x80+40+40")
        canvas = tk.Canvas(root, width=80, height=80, highlightthickness=0, bd=0)
        canvas.pack()
        canvas.create_rectangle(0, 0, 80, 40, fill="#ff0000", outline="")
        canvas.create_rectangle(0, 40, 80, 80, fill="#0000ff", outline="")
        root.update()
        time.sleep(0.3)
        frame = grabber.grab(40, 40, 80, 80)

        def pixel(x: int, y: int) -> tuple[int, int, int]:
            i = (y * 80 + x) * 4
            return frame[i + 2], frame[i + 1], frame[i]

        top_r, top_g, top_b = pixel(40, 16)
        bot_r, bot_g, bot_b = pixel(40, 64)
        print(f"  capture top RGB {top_r},{top_g},{top_b}  bottom RGB {bot_r},{bot_g},{bot_b}")
        check("capture top is red", top_r > 200 and top_g < 80 and top_b < 80)
        check("capture bottom is blue", bot_b > 200 and bot_r < 80 and bot_g < 80)
        try:
            image = tk.PhotoImage(data=b"P6 1 1 255\n" + bytes((255, 255, 255)), format="PPM")
            check("preview image", image.width() == 1 and image.height() == 1)
        except tk.TclError as exc:
            check("preview image", False, str(exc))
        root.destroy()

        # Speed on a patch the size the tool actually watches.
        t0 = time.perf_counter()
        samples = 40
        for _ in range(samples):
            frame = grabber.grab(40, 40, 160, 110)
            analyze(frame, 160, 110)
        avg_ms = (time.perf_counter() - t0) * 1000 / samples
        check("loop under a frame", avg_ms < 30, f"{avg_ms:.2f} ms")
    finally:
        grabber.close()

    if errors:
        print(f"{len(errors)} failed: {', '.join(errors)}")
        sys.exit(1)
    print("self-test passed")


def main() -> None:
    if "--self-test" in sys.argv:
        run_self_test()
        return
    root = tk.Tk()
    try:
        App(root)
        root.mainloop()
    except Exception:
        traceback.print_exc()
        try:
            messagebox.showerror("Lightning Dodge", traceback.format_exc())
        except tk.TclError:
            pass
        sys.exit(1)


if __name__ == "__main__":
    main()
