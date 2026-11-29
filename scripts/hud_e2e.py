"""End-to-end check of ``alnitak --hud``: type a command into the window and screenshot it."""

import os
import sys

from PIL import ImageGrab

import alnitak.hud as hud_module
from alnitak import cli

out = sys.argv[1]
original = hud_module.Hud


class Spy(original):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        def type_command():
            self.entry.insert(0, "qué hora es")
            self.entry.event_generate("<Return>")

        def grab():
            self.root.update_idletasks()
            x, y = self.root.winfo_rootx(), self.root.winfo_rooty()
            w, h = self.root.winfo_width(), self.root.winfo_height()
            ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(out)
            print("saved", out)
            self.close()

        self.root.after(1800, type_command)
        self.root.after(3300, grab)


hud_module.Hud = Spy
os.environ.setdefault("ALNITAK_HOME", os.environ.get("KIROCREW_SCRATCH", ".") + "/hud-e2e")
sys.exit(cli.main(["--hud", "--solid", "--lang", "es"]))
