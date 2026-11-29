"""Open the HUD, wait, and save a screenshot of the window (visual check during development).

Usage: python scripts/hud_screenshot.py OUT.png [seconds] [state]
Needs Pillow (pip install pillow). The window really appears on screen for a moment.
"""

import sys

from PIL import ImageGrab

from alnitak.hud import Hud

out = sys.argv[1]
wait = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
state = sys.argv[3] if len(sys.argv) > 3 else "idle"

hud = Hud(solid=True)  # solid background so the grab shows the real pixels
hud.post("text", "Alnitak 0.3. Escribe una orden (por ejemplo: abre calculadora).")
hud.post("state", state)


def grab():
    hud.root.update_idletasks()
    x, y = hud.root.winfo_rootx(), hud.root.winfo_rooty()
    w, h = hud.root.winfo_width(), hud.root.winfo_height()
    ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(out)
    print("saved", out, (w, h))
    hud.close()


hud.root.after(int(wait * 1000), grab)
hud.run()
