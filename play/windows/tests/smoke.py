"""Exercise launcher views under a fresh profile without starting the game."""
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import tkinter as tk
from launcher import BetterNarutoLauncher, PAGE_TITLES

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
        if name == 'resources':
            end=time.monotonic()+20
            while not app.inventory and time.monotonic() < end:
                root.update()
                time.sleep(.05)
            assert app.inventory and len(app.inventory.index)==57806,errors
    app.show_page("game")
    app.on_copy_diagnostic()
    root.update()
    assert "BNO Play" in root.clipboard_get()
    app.close()
    assert not errors,errors
    print("PASS • all six views, offline index and clipboard")
