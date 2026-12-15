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
        assert app.view.bar.winfo_reqwidth() <= w, app.view.bar.winfo_reqwidth()
        if not _:
            from unittest.mock import patch
            with patch.object(app.view, 'start') as start:
                app.view._launch_battle()
                start.assert_called_once_with(mode=68)
                app.view.compare()
                start.assert_called_with(mode=196)
                app.view.remaster()
                start.assert_called_with(mode=95)
                app.view.auto_arena=True
                app.view.fps.set(120)
                app.view._launch_battle()
                start.assert_called_with(mode=576)
                assert app.view.fps.get()==60
                app.view.contrast()
                start.assert_called_with(mode=1600)
                app.view.auto_arena=False
            print("PASS • battle 68, split 196, UHD 95, arena 576 and contrast 1600")
        app.view.change_rate()
        assert app.view.rate == (3 if _ == 0 else 2)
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


def exercise_reconnect(app):
    # A separate Win32 process exists before the user clicks Play. It starts
    # without a visible window, then exposes a minimized window for recovery.
    import subprocess
    from unittest.mock import Mock
    from bno.core import LaunchResult
    program = """
import tkinter as tk
import sys
w=tk.Tk()
w.withdraw()
w.geometry('480x320')
w.title('BNO test client')
w.update()
print('ready',flush=True)
sys.stdin.readline()
w.deiconify()
w.update()
w.iconify()
w.after(16000,w.destroy)
w.mainloop()
"""
    child=subprocess.Popen([sys.executable,"-c",program],stdin=subprocess.PIPE,
                           stdout=subprocess.PIPE,text=True,creationflags=subprocess.CREATE_NO_WINDOW)
    def until(condition,timeout=9):
        end=time.monotonic()+timeout
        while not condition():
            app.root.update()
            time.sleep(.01)
            assert time.monotonic()<end,app.session.text()
    try:
        assert child.stdout.readline().strip()=="ready"
        app.game_launcher=Mock()
        app.game_launcher.launch.return_value=LaunchResult(False,"existing",child.pid)
        app.install_path.set(str(Path(__file__).resolve().parent))
        app.embed_game.set(True)
        app.settings["auto_fullscreen"]=False
        app.on_play()
        until(lambda: app.game_process_id==child.pid)
        assert app.embedding
        until(lambda: app.recovery.winfo_ismapped())
        assert not app.game_window_hwnd
        child.stdin.write("show\n")
        child.stdin.flush()
        until(lambda: app.game_window_hwnd is not None)
        app.root.update()
        assert app.embedder.is_attached()
        assert not app.recovery.winfo_ismapped()
        assert app.status_text.get()=="Cliente aberto",app.session.text()
        app.game_launcher.launch.assert_called_once()
        print("PASS • existing process, missing window, recovery and Windows integration")
    finally:
        if app.embedder:
            app.embedder.detach()
        app.game_process_id=app.game_window_hwnd=None
        child.terminate()
        child.wait(timeout=5)


def exercise_replay():
    # The helper owns a test HWND. No game, desktop or account is captured.
    import subprocess
    exe = Path(__file__).resolve().parents[1] / "assets/video/BnoDisplay.exe"
    with subprocess.Popen([exe, "--playback-test"], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True) as helper:
        states = []
        limits = []
        for line in helper.stdout:
            if line.startswith("LIMIT "):
                limits.append(int(line.split()[1]))
                if len(limits)<6:
                    helper.stdin.write("debcu"[len(limits)-1])
                    helper.stdin.flush()
                continue
            if not line.startswith("VIEW "):
                continue
            _, mode, rate, lag = line.split()
            state = (int(mode), int(rate))
            if not states or states[-1] != state:
                states.append(state)
            if state==(1,2) and len(limits)==6:
                time.sleep(.45)
                helper.stdin.write("3p")
                helper.stdin.flush()
                limits.append("sent")
        assert helper.wait(timeout=5) == 0, states
        assert limits == [60,30,45,90,120,0,"sent"], limits
        print("PASS • Windows FPS commands",limits[:6])
        assert states[-3:] == [(1, 2), (2, 3), (0, 3)], states
        print("PASS • Windows live capture, pause, IPC, 3x and automatic return", states)


native_dpi()
if os.name == "nt":
    import subprocess
    from PIL import Image
    with tempfile.TemporaryDirectory() as pack:
        folder=Path(pack)
        Image.new("RGB",(320,200),(188,124,40)).save(folder/"Base.jpg")
        Image.new("RGB",(640,400),(24,100,222)).save(folder/"Luar.png")
        helper=Path(__file__).resolve().parents[1]/"assets/video/BnoDisplay.exe"
        subprocess.run([helper,"--arena-test",folder],check=True,timeout=15)
    exercise_replay()
with tempfile.TemporaryDirectory() as profile:
    os.environ['APPDATA'] = os.environ['XDG_CONFIG_HOME'] = profile
    root = tk.Tk()
    errors=[]
    root.report_callback_exception = lambda *args: errors.append(str(args[1]))
    from unittest.mock import patch
    with patch.object(sys, "argv", ["BNO", "--offline"]), \
         patch("launcher.discover_installation",side_effect=AssertionError("unneeded online discovery")), \
         patch("socket.socket",side_effect=AssertionError("network call")):
        app = BetterNarutoLauncher(root)
        root.update()
        assert app.current_page=="offline" and app.offline
    for name in PAGE_TITLES:
        app.show_page(name)
        root.update()
        assert app.content.winfo_ismapped(), name
        if name == "offline":
            from bno.campaign import Slots
            o = app.offline
            def settle(t=.1):
                until = time.monotonic()+t
                while o.job or o.resize_job or time.monotonic()<until:
                    root.update()
                    time.sleep(.01)
                    assert time.monotonic()<until+8,errors
            def click(x,y,button=1):
                px,py=o.points(x,y)
                o.canvas.event_generate(f"<Button-{button}>",x=px,y=py)
                root.update()
                settle()
            settle()
            assert o.page=="intro",errors
            click(985,37)
            click(897,32)
            click(897,32)
            assert o.game.speed==3 and not o.game.sound
            click(240,515)
            assert o.page=="fight"
            click(170,596)
            assert Slots(o.slots.path.parent).game.battle.turn==2
            click(1152,112)
            assert app.current_page=="dashboard"
            app.show_page("offline")
            root.update()
            settle()
            click(170,596)
            click(1087,606)
            assert o.page=="result" and o.game.coins==55
            click(299,541)
            assert o.page=="map" and o.stage==1
            click(108,238,3)
            assert o.game.coins==75
            click(1050,668)
            click(972,296)
            assert o.game.gear[0]==1 and o.game.coins==15
            click(1112,166)
            click(1080,31)
            click(579,290)
            assert o.slots.slot==2 and o.game.cleared==0
            o.select(1)
            assert o.game.cleared==1
            o.fullscreen()
            settle()
            o.fullscreen()
            settle()
            assert not o.zoom
            print("PASS • offline intro, turn, pause, resume, loot, shop, slots and F11")
        if name == "resources":
            end=time.monotonic()+20
            while not app.inventory and time.monotonic() < end:
                root.update()
                time.sleep(.05)
            assert app.inventory and len(app.inventory.index)==57806,errors
    from zipfile import ZipFile
    from bno.resources import Inventory
    source_path, target_path = Path(profile)/"capture.zip", Path(profile)/"complete.zip"
    prefix = "PT_NarutoAlpha6.00Build300/assets/scene/map/"
    captures = {prefix+"10054/ImgItem/first.jpg": b"first", prefix+"10055/ImgItem/second.jpg": b"second"}
    with ZipFile(source_path, "w") as archive:
        for key,data in captures.items():
            archive.writestr("resources/"+key, data)
    app.inventory = Inventory({key:len(data) for key,data in captures.items()}).read(source_path)
    app.show_page("events")
    app.show_page("resources")
    root.update()

    def descendants(widget):
        for child in widget.winfo_children():
            yield child
            yield from descendants(child)

    search = next(w for w in descendants(app.content) if isinstance(w, tk.Entry))
    search.insert(0, "first.jpg")
    button = next(w for w in descendants(app.content) if isinstance(w, tk.Button)
                  and w.cget("text") == "Exportar tudo em ZIP")
    with patch("bno.inventory_view.filedialog.asksaveasfilename", return_value=str(target_path)), \
         patch("bno.inventory_view.messagebox.showinfo") as info, \
         patch("bno.inventory_view.messagebox.showwarning") as warning:
        button.invoke()
        end = time.monotonic()+15
        while not (info.called or warning.called) and time.monotonic()<end:
            root.update()
            time.sleep(.02)
        assert info.called and not warning.called, (errors, warning.call_args)
    with ZipFile(target_path) as archive:
        assert set(archive.namelist()) == {"inventario.json", "registros.json"} | {
            "resources/"+key for key in captures}
    print("PASS • exportação completa pelo botão com busca filtrada")
    app.show_page("events")
    app._open_hermes()
    end = time.monotonic()+12
    while app.hermes_window.active and time.monotonic()<end:
        root.update()
        time.sleep(.05)
    assert "HERMES NINJA" in app.hermes_window.box.get("1.0","end")
    app.hermes_window.performance()
    assert "Abra o jogo" in app.hermes_window.box.get("1.0","end")
    app.hermes_window.window.destroy()
    print("PASS • janela do Hermes, diagnóstico e ausência de sessão")
    app.show_page("game")
    exercise_fullscreen(app)
    if os.name == "nt":
        exercise_reconnect(app)
    app.on_copy_diagnostic()
    root.update()
    assert "BNO Play" in root.clipboard_get()
    app.close()
    assert not errors,errors
    print("PASS • all eight views, offline index and clipboard")
