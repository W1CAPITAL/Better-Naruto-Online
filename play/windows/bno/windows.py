from __future__ import annotations

import ctypes
import os
from ctypes import wintypes

WS_CHILD = 0x40000000
WS_POPUP = 0x80000000
WS_VISIBLE = 0x10000000
WS_CAPTION = 0x00C00000
WS_THICKFRAME = 0x00040000
WS_SYSMENU = 0x00080000
WS_MINIMIZEBOX = 0x00020000
WS_MAXIMIZEBOX = 0x00010000
GWL_STYLE = -16
WM_CLOSE = 0x0010
SWP_NOZORDER = 0x0004
SWP_FRAMECHANGED = 0x0020
SWP_SHOWWINDOW = 0x0040

_FRAME_STYLES = WS_POPUP | WS_CAPTION | WS_THICKFRAME | WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX


def child_window_style(style: int) -> int:
    """Convert a top-level window style into a borderless embedded child style."""
    return (int(style) & ~_FRAME_STYLES) | WS_CHILD | WS_VISIBLE


class NativeWindowEmbedder:
    """Embeds the official Windows launcher window inside a Tk host frame."""

    def __init__(self):
        if os.name != "nt":
            raise OSError("A incorporacao da janela oficial exige Windows.")
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.user32.IsWindowVisible.argtypes = [wintypes.HWND]
        self.user32.IsWindowVisible.restype = wintypes.BOOL
        self.user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        self.user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        self.user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        self.user32.GetWindowRect.restype = wintypes.BOOL
        self.user32.GetParent.argtypes = [wintypes.HWND]
        self.user32.GetParent.restype = wintypes.HWND
        self.user32.SetParent.argtypes = [wintypes.HWND, wintypes.HWND]
        self.user32.SetParent.restype = wintypes.HWND
        self.user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
        self.user32.SetWindowPos.restype = wintypes.BOOL
        if ctypes.sizeof(ctypes.c_void_p) == 8:
            self._get_style = self.user32.GetWindowLongPtrW
            self._set_style = self.user32.SetWindowLongPtrW
            self._get_style.restype = ctypes.c_ssize_t
            self._set_style.restype = ctypes.c_ssize_t
        else:
            self._get_style = self.user32.GetWindowLongW
            self._set_style = self.user32.SetWindowLongW
            self._get_style.restype = ctypes.c_long
            self._set_style.restype = ctypes.c_long
        self._get_style.argtypes = [wintypes.HWND, ctypes.c_int]
        self._set_style.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
        self.user32.IsWindow.argtypes = [wintypes.HWND]
        self.user32.IsWindow.restype = wintypes.BOOL
        self.host_hwnd = None
        self.owner_pid = None
        self.attached_hwnd: int | None = None
        self.original_parent: int | None = None
        self.original_style: int | None = None
        self.original_rect: tuple[int, int, int, int] | None = None

    @staticmethod
    def process_family(process_id: int) -> set[int]:
        ids = {int(process_id)}
        try:
            import psutil
            process = psutil.Process(process_id)
            ids.update(child.pid for child in process.children(recursive=True))
        except (ImportError,OSError,ValueError):
            pass
        except psutil.Error:
            pass
        return ids

    def request_close(self, hwnd: int, process_id: int) -> bool:
        if not hwnd or not self.user32.IsWindow(hwnd):
            return False
        pid = wintypes.DWORD()
        self.user32.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
        if pid.value not in self.process_family(process_id):
            return False
        sender = self.user32.PostMessageW
        sender.argtypes = (wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM)
        sender.restype = wintypes.BOOL
        return bool(sender(hwnd,WM_CLOSE,0,0))

    def find_window(self, process_id: int, *, include_hidden=False) -> int | None:
        found: list[tuple[bool,int,int]] = []
        process_ids = self.process_family(process_id)
        enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        self.user32.EnumWindows.argtypes = [enum_proc, wintypes.LPARAM]
        self.user32.EnumWindows.restype = wintypes.BOOL

        def callback(hwnd, _lparam):
            visible=bool(self.user32.IsWindowVisible(hwnd))
            if not visible and not include_hidden:
                return True
            pid = wintypes.DWORD()
            self.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if int(pid.value) not in process_ids:
                return True
            rect = wintypes.RECT()
            if not self.user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return True
            area = max(0, rect.right - rect.left) * max(0, rect.bottom - rect.top)
            if area > 0:
                found.append((visible,area,int(hwnd)))
            return True

        self.user32.EnumWindows(enum_proc(callback), 0)
        return max(found)[2] if found else None

    def restore_minimized(self, hwnd: int) -> bool:
        self.user32.IsIconic.argtypes = [wintypes.HWND]
        self.user32.ShowWindowAsync.argtypes = [wintypes.HWND, ctypes.c_int]
        if not self.user32.IsIconic(hwnd):
            return False
        self.user32.ShowWindowAsync(hwnd, 9)  # SW_RESTORE, before SetParent
        return True

    def focus(self, pid: int) -> bool:
        hwnd = self.find_window(pid)
        if not hwnd:
            return False
        self.user32.SetForegroundWindow.argtypes = [wintypes.HWND]
        self.restore_minimized(hwnd)
        return bool(self.user32.SetForegroundWindow(hwnd))

    def attach(self, hwnd: int, host_hwnd: int, width: int, height: int) -> None:
        if not hwnd or not host_hwnd:
            raise ValueError("Handle da janela oficial ou do painel invalido.")
        self.original_parent = int(self.user32.GetParent(hwnd) or 0)
        self.original_style = int(self._get_style(hwnd, GWL_STYLE))
        rect = wintypes.RECT()
        if self.user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            self.original_rect = (rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top)
        new_style = child_window_style(self.original_style)
        pid = wintypes.DWORD()
        self.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        self.owner_pid = pid.value
        self.host_hwnd = host_hwnd
        ctypes.set_last_error(0)
        if not self._set_style(hwnd, GWL_STYLE, new_style) and ctypes.get_last_error():
            raise ctypes.WinError(ctypes.get_last_error())
        ctypes.set_last_error(0)
        if not self.user32.SetParent(hwnd, host_hwnd) and ctypes.get_last_error():
            error = ctypes.get_last_error()
            self._set_style(hwnd, GWL_STYLE, self.original_style)
            raise ctypes.WinError(error)
        self.attached_hwnd = int(hwnd)
        if not self.user32.SetWindowPos(hwnd, 0, 0, 0, max(1, int(width)), max(1, int(height)),
                                      SWP_NOZORDER | SWP_FRAMECHANGED | SWP_SHOWWINDOW):
            error = ctypes.get_last_error()
            self.detach()
            raise ctypes.WinError(error)

    def is_attached(self) -> bool:
        hwnd = self.attached_hwnd
        if not hwnd or not self.user32.IsWindow(hwnd):
            return False
        pid = wintypes.DWORD()
        self.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return pid.value == self.owner_pid and self.user32.GetParent(hwnd) == self.host_hwnd

    def resize(self, width: int, height: int) -> None:
        if not self.is_attached():
            return
        self.user32.SetWindowPos(
            self.attached_hwnd, 0, 0, 0, max(1, int(width)), max(1, int(height)),
            SWP_NOZORDER | SWP_SHOWWINDOW,
        )

    def detach(self) -> None:
        hwnd = self.attached_hwnd
        if not hwnd:
            return
        try:
            if not self.is_attached():
                return
            if self.original_style is not None:
                self._set_style(hwnd, GWL_STYLE, self.original_style)
            if self.original_parent is not None:
                self.user32.SetParent(hwnd, self.original_parent)
            if self.original_rect:
                left, top, width, height = self.original_rect
                self.user32.SetWindowPos(hwnd, 0, left, top, max(1, width), max(1, height), SWP_NOZORDER | SWP_FRAMECHANGED | SWP_SHOWWINDOW)
        finally:
            self.attached_hwnd = None
            self.original_parent = None
            self.original_style = None
            self.original_rect = None


def native_dpi():
    """Call before Tk creates any HWND, including the hidden root."""
    if os.name == "nt":
        try:
            ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except AttributeError:
            ctypes.windll.user32.SetProcessDPIAware()


class GameKeys:
    """F6 to F11 only while our own window is in front, even with child focus."""

    def __init__(self):
        self.previous = set()
        if os.name == "nt":
            self.api = ctypes.WinDLL("user32")
            self.api.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
            self.api.GetAncestor.restype = wintypes.HWND
            self.api.GetForegroundWindow.restype = wintypes.HWND
            self.api.GetAsyncKeyState.argtypes = [ctypes.c_int]
            self.api.GetAsyncKeyState.restype = ctypes.c_short

    def owner(self, widget):
        return self.api.GetAncestor(widget.winfo_id(), 2) if os.name == "nt" else widget.winfo_id()

    def poll(self, root, bar):
        if os.name != "nt":
            return True, set()
        foreground = self.api.GetForegroundWindow()
        active = foreground and self.api.GetAncestor(foreground, 2)
        if not active or (active != self.owner(root) and (bar is None or active != self.owner(bar))):
            self.previous.clear()
            return False, set()
        pressed = {vk for vk in range(0x75, 0x7B) if self.api.GetAsyncKeyState(vk) & 0x8000}
        new = pressed - self.previous
        self.previous = pressed
        return True, new
