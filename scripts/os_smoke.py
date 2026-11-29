"""Manual smoke test for window control and the clipboard on the machine it runs on.

It never touches your real windows: a throwaway Tk window (in another process) is the target.
The clipboard content is saved and restored.  Usage: python scripts/os_smoke.py
"""

import ctypes
import subprocess
import sys
import time

from alnitak import platform_ops as p

# ---- clipboard round trip (restores whatever you had copied)
original = p.clipboard_get()
p.clipboard_set("Alnitak ñandú prueba ✓ 日本")
got = p.clipboard_get()
p.clipboard_set("")
empty = p.clipboard_get()
p.clipboard_set(original)
print("clipboard roundtrip:", got == "Alnitak ñandú prueba ✓ 日本", "| cleared:", empty == "",
      "| restored:", p.clipboard_get() == original)

if not sys.platform.startswith("win"):
    sys.exit(0)

# ---- windows: act on a helper window we create ourselves
child = subprocess.Popen([sys.executable, "-c", (
    "import tkinter as t,time;r=t.Tk();r.title('Alnitak-smoke-target');"
    "r.geometry('500x300+200+200');r.attributes('-topmost',True);r.update()\n"
    "end=time.time()+25\n"
    "while time.time()<end:\n"
    "    r.update();time.sleep(0.02)\n")])
time.sleep(1.5)
u = ctypes.windll.user32
hwnd = u.FindWindowW(None, "Alnitak-smoke-target")
print("target found by Alnitak:", p.active_window_title() == "Alnitak-smoke-target")


def rect():
    r = ctypes.wintypes.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right - r.left, r.bottom - r.top


import ctypes.wintypes  # noqa: E402

p.window_action("snap_left")
time.sleep(0.4)
left = rect()
p.window_action("snap_right")
time.sleep(0.4)
right = rect()
print("snap left/right:", left[0] < right[0] and abs(left[2] - right[2]) <= 2, left, right)
p.window_action("maximize")
time.sleep(0.4)
print("maximize:", bool(u.IsZoomed(hwnd)))
p.window_action("minimize")
time.sleep(0.4)
print("minimize:", bool(u.IsIconic(hwnd)))
u.ShowWindow(hwnd, 9)
time.sleep(0.4)
p.window_action("close")
time.sleep(1.0)
print("close (WM_CLOSE):", not u.IsWindow(hwnd) or child.poll() is not None)
child.terminate()
