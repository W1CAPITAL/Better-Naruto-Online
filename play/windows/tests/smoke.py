"""Exercise launcher views under a fresh profile without starting the game."""
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import tkinter as tk
from launcher import BetterNarutoLauncher, PAGE_TITLES

from bno.windows import NativeWindowEmbedder, native_dpi


def exercise_fullscreen(app):
    # A real Win32 child, with no launch of any game or network requests.
    import ctypes
    from ctypes import wintypes
    root = app.root
    root.update()
    old = app.game_host.winfo_width(), app.game_host.winfo_height()
    client = 42
    if os.name == "nt":
        app.embedder = NativeWindowEmbedder()
        u = app.embedder.user32
        u.CreateWindowExW.restype = wintypes.HWND
        u.DestroyWindow.argtypes = [wintypes.HWND]
        client = u.CreateWindowExW(0,"STATIC","BNO fixture",0x10CF0000,0,0,480,320,0,0,0,0)
        assert client
        app.embedder.attach(client,app.game_host.winfo_id(),*old)
    app.game_window_hwnd = client
    app.game_placeholder.place_forget()
    for _ in range(2):
        app.view.toggle()
        root.update()
        assert not app.sidebar.winfo_ismapped()
        assert not app.game_header.winfo_ismapped()
        w,h = app.game_host.winfo_width(),app.game_host.winfo_height()
        assert (w,h) == (root.winfo_width(),root.winfo_height()), (w,h)
        if os.name == "nt":
            rect = wintypes.RECT()
            assert u.GetWindowRect(client,ctypes.byref(rect))
            assert (w,h)==(rect.right-rect.left,rect.bottom-rect.top)
            assert (w,h)==(root.winfo_screenwidth(),root.winfo_screenheight())
        app.view._bar(True)
        root.update()
        app.view.toggle()
        root.update()
        assert app.sidebar.winfo_ismapped() and app.game_header.winfo_ismapped()
        assert (app.game_host.winfo_width(),app.game_host.winfo_height()) == old
    if os.name == "nt":
        root.state("zoomed")
        root.update()
        app.view.toggle()
        root.update()
        assert app.game_host.winfo_width() == root.winfo_screenwidth()
        assert app.game_host.winfo_height() == root.winfo_screenheight()
        app.view.toggle()
        root.update()
        assert root.state() == "zoomed"
    print(f"PASS • host {old} -> {w} x {h} -> {old}")
    app.view.settings()
    root.update()
    app.view.dialog.destroy()
    if os.name == "nt":
        app.embedder.detach()
        assert u.GetParent(client) is None
        u.DestroyWindow(client)
    app.game_window_hwnd = None


native_dpi()
with tempfile.TemporaryDirectory() as profile:
    os.environ['APPDATA'] = os.environ['XDG_CONFIG_HOME'] = profile
    root = tk.Tk()
    errors=[]
    root.report_callback_exception = lambda *args: errors.append(str(args[1]))
    app = BetterNarutoLauncher(root)
    for name in PAGE_TITLES:
        app.show_page(name)
        root.update()
        assert app.content.winfo_ismapped(), name
        if name == "training":
            from types import SimpleNamespace
            t = app.training
            t.zone("campo")
            t.jump(SimpleNamespace(x=0,y=t.canvas.winfo_height()-1))
            assert t.player["x"] == 0 and t.player["y"] == 300
            t.speed(2)
            t.key(SimpleNamespace(keysym="Right"))
            assert t.player["x"] == 2
            t.level.set("83")
            t.edit_level()
            assert t.world.get(t.who)["level"] == 83
            t.level.set("-20")
            t.edit_level()
            assert t.world.get(t.who)["level"] == 83
            t.cancel()
            t.paint()
        if name == "resources":
            end=time.monotonic()+20
            while not app.inventory and time.monotonic() < end:
                root.update()
                time.sleep(.05)
            assert app.inventory and len(app.inventory.index)==57806,errors
    app.show_page("game")
    exercise_fullscreen(app)
    app.on_copy_diagnostic()
    root.update()
    assert "BNO Play" in root.clipboard_get()
    app.close()
    assert not errors,errors
    print("PASS • all seven views, offline index and clipboard")
