"""Capture the README images from the real HUD (dev only, needs Pillow and a visible screen).

Usage: python scripts/capture_readme.py OUT_DIR
Writes: hud.png (standing by), hud-voice.png (reacting to a loud voice), hud-wake.png (wake word
armed, microphone indicator) and hud.gif (short animation while listening).
"""

import math
import sys
import time
from pathlib import Path

from PIL import Image, ImageGrab

from alnitak.hud import Hud

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)


def grab(hud):
    hud.root.update_idletasks()
    x, y = hud.root.winfo_rootx(), hud.root.winfo_rooty()
    w, h = hud.root.winfo_width(), hud.root.winfo_height()
    return ImageGrab.grab(bbox=(x, y, x + w, y + h))


def shot(name, text, state="idle", level=0.0, armed=False, wait=3.2):
    hud = Hud(solid=True)
    hud.lang = lambda: "es"
    hud.post("text", text)
    hud.post("state", state)
    if armed:
        hud.wake_word = "alnitak"
        hud.post("armed", True)
    hud.level_source = lambda: level

    def done():
        grab(hud).save(out / name, optimize=True)
        print("saved", name)
        hud.close()

    hud.root.after(int(wait * 1000), done)
    hud.run()


def animation(name, frames=36, every_ms=70, width=380):
    hud = Hud(solid=True)
    hud.lang = lambda: "es"
    hud.post("text", "> Alnitak, abre la calculadora")
    hud.post("state", "listening")
    start = time.perf_counter()
    # a speech-like loudness envelope: syllables over a slow phrase contour
    hud.level_source = lambda: max(0.0, min(1.0, 0.55 + 0.35 * math.sin(
        (time.perf_counter() - start) * 9) * abs(math.sin((time.perf_counter() - start) * 1.7))))
    captured = []

    def take():
        img = grab(hud)
        ratio = width / img.width
        captured.append(img.resize((width, int(img.height * ratio)), Image.LANCZOS))
        if len(captured) < frames:
            hud.root.after(every_ms, take)
        else:
            palette = [f.convert("P", palette=Image.ADAPTIVE, colors=96) for f in captured]
            palette[0].save(out / name, save_all=True, append_images=palette[1:],
                            duration=every_ms, loop=0, optimize=True, disposal=2)
            print("saved", name, len(captured), "frames")
            hud.close()

    hud.root.after(2600, take)  # after the opening animation
    hud.run()


shot("hud.png", "Alnitak 0.6.1. Escribe una orden (por ejemplo: abre calculadora).")
shot("hud-voice.png", "> Alnitak, qué hora es", state="listening", level=0.95)
shot("hud-wake.png", "La hora es 19:30.", armed=True)
animation("hud.gif")
for path in sorted(out.iterdir()):
    print(f"{path.name}: {path.stat().st_size // 1024} KB")
