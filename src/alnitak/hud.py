"""Animated HUD: a golden holographic sphere that wakes up when Alnitak starts.

Pure ``tkinter`` (ships with Python), no extra dependencies. The window shows a
rotating wireframe sphere, tilted rings, orbiting particles and a pulsing core.
It reacts to the assistant state (idle, listening, thinking, speaking) and has a
text box so it works without a microphone.

The pure maths helpers at the top are importable and testable without a display.
"""

from __future__ import annotations

import math
import queue
import random
import sys
import threading
import time
from pathlib import Path

from .i18n import t
from .text import clean

IS_WIN = sys.platform.startswith("win")

BG = "#04070d"
BG_RGB = (4, 7, 13)
HOT = (255, 240, 200)
AMBER = (255, 182, 46)
DEEP = (150, 92, 10)
DIM = (62, 40, 8)
INTRO_SECONDS = 2.2
FRAME_MS = 33

ENERGY = {"idle": 0.32, "listening": 1.0, "thinking": 0.78, "speaking": 0.6}


# ------------------------------------------------------------------ maths

def lerp(a: float, b: float, x: float) -> float:
    return a + (b - a) * x


def mix(c1, c2, x: float) -> str:
    x = max(0.0, min(1.0, x))
    return "#%02x%02x%02x" % tuple(int(lerp(a, b, x)) for a, b in zip(c1, c2))


def ease_out_cubic(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def rot_x(a: float):
    c, s = math.cos(a), math.sin(a)
    return ((1, 0, 0), (0, c, -s), (0, s, c))


def rot_y(a: float):
    c, s = math.cos(a), math.sin(a)
    return ((c, 0, s), (0, 1, 0), (-s, 0, c))


def rot_z(a: float):
    c, s = math.cos(a), math.sin(a)
    return ((c, -s, 0), (s, c, 0), (0, 0, 1))


def matmul(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3))
                 for i in range(3))


def apply(m, p):
    x, y, z = p
    return (m[0][0] * x + m[0][1] * y + m[0][2] * z,
            m[1][0] * x + m[1][1] * y + m[1][2] * z,
            m[2][0] * x + m[2][1] * y + m[2][2] * z)


def smooth_level(current: float, raw: float) -> float:
    """Follow the microphone level: rise fast when you speak, fall slowly when you stop."""
    raw = max(0.0, min(1.0, raw))
    return current + (raw - current) * (0.6 if raw > current else 0.12)


def voice_ring_points(cx: float, cy: float, radius: float, level: float, t: float, n: int = 96):
    """Flat [x0, y0, x1, y1, ...] of a closed ring whose edge ripples with the voice level."""
    flat = []
    for i in range(n + 1):  # n + 1 closes the loop
        a = 2 * math.pi * i / n
        ripple = (0.5 * math.sin(3 * a + 4.1 * t) + 0.3 * math.sin(7 * a - 6.3 * t)
                  + 0.2 * math.sin(11 * a + 9.7 * t))
        r = radius * (1 + 0.28 * level * ripple)
        flat.extend((cx + r * math.cos(a), cy + r * math.sin(a)))
    return flat


def split_front_back(points):
    """Split a closed loop of (x, y, z) into the part facing the viewer (z > 0) and the rest.

    Both halves share their end points so the two polylines meet without a gap.
    """
    n = len(points)
    zs = [p[2] for p in points]
    if all(z > 0 for z in zs):
        return points + [points[0]], []
    if all(z <= 0 for z in zs):
        return [], points + [points[0]]
    k = next(i for i in range(n) if zs[i] > 0 and zs[i - 1] <= 0)
    rolled = points[k:] + points[:k]
    m = 0
    while m < n and rolled[m][2] > 0:
        m += 1
    return rolled[: m + 1], rolled[m:] + [rolled[0]]


def build_curves(samples: int = 60):
    """Unit-sphere meridians and parallels plus four tilted rings, as 3D point loops."""
    angles = [2 * math.pi * i / samples for i in range(samples)]
    curves = []
    for i in range(12):  # each great circle through the poles gives two meridians
        phi = math.pi * i / 12
        pts = [(math.sin(a) * math.cos(phi), math.cos(a), math.sin(a) * math.sin(phi))
               for a in angles]
        curves.append({"pts": pts, "radius": 1.0, "tilt": (0.0, 0.0), "spin": 0.0,
                       "dash": None if i % 3 else (6, 3), "glow": i % 4 == 0, "bright": 0.8})
    for lat in (-62, -31, 0, 31, 62):
        r, h = math.cos(math.radians(lat)), math.sin(math.radians(lat))
        pts = [(r * math.cos(a), h, r * math.sin(a)) for a in angles]
        curves.append({"pts": pts, "radius": 1.0, "tilt": (0.0, 0.0), "spin": 0.0,
                       "dash": None, "glow": lat == 0, "bright": 0.7})
    rings = [(1.34, (1.15, 0.2), 0.55, None, 1.0), (1.58, (0.35, -0.7), -0.42, (10, 5), 0.9),
             (1.82, (-0.6, 0.5), 0.3, (2, 7), 0.75), (1.46, (0.05, 1.2), -0.25, (16, 6), 0.85)]
    for radius, tilt, spin, dash, bright in rings:
        pts = [(math.cos(a), 0.0, math.sin(a)) for a in angles]
        curves.append({"pts": pts, "radius": radius, "tilt": tilt, "spin": spin,
                       "dash": dash, "glow": True, "bright": bright})
    for curve in curves:
        curve["tilt_m"] = matmul(rot_x(curve["tilt"][0]), rot_z(curve["tilt"][1]))
    return curves


def _dpi_aware() -> None:
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001 - older Windows or non-Windows: keep defaults
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:  # noqa: BLE001
            pass


ASSETS = Path(__file__).resolve().parent / "assets"
APP_ID = "cr4ck3r-ssh.Alnitak"  # groups the taskbar button under Alnitak, not under Python


def _app_user_model_id() -> None:
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    except Exception:  # noqa: BLE001
        pass


# -------------------------------------------------------------------- HUD

class Hud:
    def __init__(self, on_command=None, on_close=None, solid: bool = False, size: int = 460,
                 frameless=None, lang=lambda: "en", on_settings=None):
        import tkinter as tk
        from tkinter import font as tkfont

        if IS_WIN:
            _dpi_aware()
            _app_user_model_id()
        self.tk = tk
        self.root = tk.Tk()
        self.root.title("Alnitak")
        self._set_icon()
        self.root.configure(bg=BG)
        self.on_command, self.on_close, self.lang = on_command, on_close, lang
        self.on_settings = on_settings  # called with this Hud when the gear is clicked
        scale = max(1.0, self.root.winfo_fpixels("1i") / 96)
        self.size = int(size * scale)
        self.max_alpha = 1.0 if solid else 0.97
        self.level_source = None  # callable returning the microphone level, 0..1
        self.voice_level = 0.0
        self.armed, self.wake_word = False, "alnitak"  # always-on listening (--wake)
        self.R = self.size * 0.18
        self.frameless = IS_WIN if frameless is None else frameless
        self._events = queue.Queue()
        self._state, self._speak_until, self._closed = "idle", 0.0, False
        self.energy, self.t0 = 0.0, time.perf_counter()
        self._drag = (0, 0)

        families = set(tkfont.families())
        mono = next((f for f in ("Consolas", "Menlo", "DejaVu Sans Mono", "Courier New")
                     if f in families), "Courier")
        sans = next((f for f in ("Segoe UI", "SF Pro Text", "Helvetica Neue", "DejaVu Sans",
                                 "Arial") if f in families), "Helvetica")
        self.fonts = (mono, sans)

        if self.frameless:
            self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        if IS_WIN and not solid:
            self.root.wm_attributes("-transparentcolor", BG)  # the sphere floats on the desktop
        self.root.attributes("-alpha", 0.0)

        self.canvas = tk.Canvas(self.root, width=self.size, height=self.size, bg=BG,
                                highlightthickness=0, bd=0)
        self.canvas.pack()
        self.reply = tk.Label(self.root, text="", bg=BG, fg="#ffd98a", font=(sans, 10),
                              wraplength=self.size - 40, justify="center", height=3)
        self.reply.pack(padx=20)
        self.input_row = tk.Frame(self.root, bg=BG)
        self.input_row.pack(fill="x", padx=28, pady=(4, 6))
        self.entry = tk.Entry(self.input_row, bg="#0a1220", fg="#ffcf6a",
                              insertbackground="#ffb62e",
                              relief="flat", font=(mono, 11), highlightthickness=1,
                              highlightbackground="#5a3d08", highlightcolor="#ffb62e")
        self.entry.pack(side="left", fill="x", expand=True, ipady=5)
        self.talk_button = None  # the ● button, added by enable_talk_button() in voice mode
        self._mono = mono
        self.confirm_bar = tk.Frame(self.root, bg=BG)
        self.yes_button = tk.Button(self.confirm_bar, bg="#1a1204", fg="#ffcf6a", relief="flat",
                                    activebackground="#3a2806", activeforeground="#fff0c8",
                                    font=(mono, 10), width=8, command=lambda: self._answer(True))
        self.no_button = tk.Button(self.confirm_bar, bg="#1a1204", fg="#ffcf6a", relief="flat",
                                   activebackground="#3a2806", activeforeground="#fff0c8",
                                   font=(mono, 10), width=8, command=lambda: self._answer(False))
        self.yes_button.pack(side="left", padx=6)
        self.no_button.pack(side="left", padx=6)
        self._pending = None

        self._build_scene(mono)
        self.entry.bind("<Return>", self._submit)
        self.root.bind("<Escape>", lambda _e: self.close())
        self.root.bind("<Control-comma>", lambda _e: self.open_settings())
        self.canvas.bind("<ButtonPress-1>", self._press)
        self.canvas.bind("<B1-Motion>", self._motion)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - self.root.winfo_reqwidth()) // 2
        y = max(0, (self.root.winfo_screenheight() - self.root.winfo_reqheight()) // 3)
        self.root.geometry(f"+{x}+{y}")
        self.entry.focus_set()
        if self.frameless and IS_WIN:
            self.root.after(10, self._show_in_taskbar)
        self.root.after(FRAME_MS, self._tick)

    def _set_icon(self) -> None:
        try:
            if IS_WIN:
                self.root.iconbitmap(default=str(ASSETS / "alnitak.ico"))
            else:
                self._icon = self.tk.PhotoImage(file=str(ASSETS / "alnitak.png"))
                self.root.iconphoto(True, self._icon)
        except Exception:  # noqa: BLE001 - a missing icon must never stop the assistant
            pass

    def _show_in_taskbar(self) -> None:
        """A borderless Tk window is a "tool window" that Windows hides from the taskbar and
        Alt+Tab. Mark it as an app window so people can find it again."""
        try:
            import ctypes

            user32 = ctypes.windll.user32
            hwnd = user32.GetParent(self.root.winfo_id())
            gwl_exstyle, ws_ex_toolwindow, ws_ex_appwindow = -20, 0x80, 0x40000
            style = user32.GetWindowLongW(hwnd, gwl_exstyle)
            user32.SetWindowLongW(hwnd, gwl_exstyle,
                                  (style & ~ws_ex_toolwindow) | ws_ex_appwindow)
            self.root.withdraw()
            self.root.after(10, self.root.deiconify)
        except Exception:  # noqa: BLE001
            pass

    # ----------------------------------------------------------- scene

    def _build_scene(self, mono: str) -> None:
        c, rnd = self.canvas, random.Random(11)
        self.cx = self.cy = self.size / 2
        self.tick_ring = c.create_oval(0, 0, 1, 1, outline="#6b4708", width=5, dash=(1, 4))
        self.thin_ring = c.create_oval(0, 0, 1, 1, outline="#3d2a07", width=1)
        self.arcs = [c.create_arc(0, 0, 1, 1, style="arc", outline=col, width=w, start=0,
                                  extent=ext)
                     for col, w, ext in (("#ffb62e", 2, 70), ("#b97a12", 2, 110),
                                         ("#ffd27a", 1, 40))]
        self.curves = build_curves()
        for curve in self.curves:
            dash = curve["dash"]
            curve["glow_item"] = (c.create_line(-9, -9, -9, -9, fill="#2a1b04", width=4)
                                  if curve["glow"] else None)
            curve["back_item"] = c.create_line(-9, -9, -9, -9, fill="#2a1c05", width=1,
                                               dash=dash)
            curve["front_item"] = c.create_line(-9, -9, -9, -9, fill="#ffb62e", width=1,
                                                dash=dash)
        self.particles = []
        for _ in range(90):
            direction = (rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))
            norm = math.sqrt(sum(v * v for v in direction)) or 1.0
            radius = rnd.uniform(0.45, 1.95)
            self.particles.append({
                "p": tuple(v / norm * radius for v in direction),
                "spin": rnd.uniform(-0.6, 0.6), "phase": rnd.uniform(0, 6.28),
                "size": rnd.uniform(0.8, 2.2),
                "item": c.create_oval(-9, -9, -9, -9, fill="#ffb62e", outline=""),
            })
        self.voice_glow = c.create_line(-9, -9, -9, -9, fill="#3a2706", width=7, smooth=True)
        self.voice_ring = c.create_line(-9, -9, -9, -9, fill="#ffd27a", width=2, smooth=True)
        self.core = [c.create_oval(0, 0, 1, 1, fill=BG, outline="") for _ in range(6)]
        self.core_arcs = [c.create_arc(0, 0, 1, 1, style="arc", outline=col, width=2, start=0,
                                       extent=ext)
                          for col, ext in (("#fff0c8", 80), ("#ffb62e", 120), ("#ffd27a", 50))]
        self.title = c.create_text(self.cx, self.size - 30, text="A L N I T A K",
                                   fill="#ffb62e", font=(mono, 13, "bold"))
        self.state_text = c.create_text(self.cx, self.size - 12, text="", fill="#8a5d0b",
                                        font=(mono, 9))
        # Privacy indicator: visible whenever the microphone is being watched continuously.
        self.mic_item = c.create_text(14, 12, anchor="nw", text="", fill="#ffb62e", font=(mono, 9))
        if self.frameless:
            self.close_text = c.create_text(self.size - 16, 14, text="×", fill="#8a5d0b",
                                            font=(mono, 15))
            c.tag_bind(self.close_text, "<Button-1>", lambda _e: self.close())
        if self.on_settings is not None:
            gear_x = self.size - (42 if self.frameless else 16)
            self.gear_text = c.create_text(gear_x, 14, text="⚙", fill="#8a5d0b",
                                           font=(mono, 14))
            c.tag_bind(self.gear_text, "<Button-1>", lambda _e: self.open_settings())
            c.tag_bind(self.gear_text, "<Enter>",
                       lambda _e: c.itemconfigure(self.gear_text, fill="#ffb62e"))
            c.tag_bind(self.gear_text, "<Leave>",
                       lambda _e: c.itemconfigure(self.gear_text, fill="#8a5d0b"))

    def enable_talk_button(self, begin, end) -> None:
        """Add the ● button next to the text box: hold it with the mouse to talk. It works
        where a global key cannot (Wayland, macOS without Input Monitoring)."""
        if self.talk_button is not None:
            return
        tk = self.tk
        self.talk_button = tk.Label(self.input_row, text="●", bg="#1a1204", fg="#ffb62e",
                                    font=(self._mono, 14), padx=10, cursor="hand2")
        self.talk_button.pack(side="left", padx=(6, 0), fill="y")

        def press(_event) -> None:
            self.talk_button.configure(bg="#5a3d08", fg="#fff0c8")
            begin()

        def release(_event) -> None:
            self.talk_button.configure(bg="#1a1204", fg="#ffb62e")
            end()

        self.talk_button.bind("<ButtonPress-1>", press)
        self.talk_button.bind("<ButtonRelease-1>", release)  # Tk grabs the pointer: always comes

    def open_settings(self) -> None:
        if self.on_settings is not None and not self._closed:
            self.on_settings(self)

    # ------------------------------------------------------ thread-safe API

    def post(self, kind: str, value=None) -> None:
        self._events.put((kind, value))

    def ask(self, prompt: str, timeout: float = 60.0) -> bool:
        """Block the calling (worker) thread until the user clicks Yes or No."""
        done, box = threading.Event(), []
        self.post("ask", (prompt, done, box))
        done.wait(timeout)
        return bool(box and box[0])

    def run(self) -> None:
        self.root.mainloop()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._pending:
            self._pending[1].set()
        if self.on_close:
            self.on_close()
        try:
            self.root.destroy()
        except Exception:  # noqa: BLE001
            pass

    # --------------------------------------------------------- UI events

    def _submit(self, _event) -> None:
        text = self.entry.get().strip()
        self.entry.delete(0, "end")
        if text and self.on_command:
            self.reply.config(text=f"> {text}")
            self.post("state", "thinking")
            self.on_command(text)

    def _press(self, event) -> None:
        self._drag = (event.x_root - self.root.winfo_x(), event.y_root - self.root.winfo_y())

    def _motion(self, event) -> None:
        if self.frameless:
            self.root.geometry(f"+{event.x_root - self._drag[0]}+{event.y_root - self._drag[1]}")

    def _answer(self, value: bool) -> None:
        if self._pending:
            self._pending[2].append(value)
            self._pending[1].set()
            self._pending = None
        self.confirm_bar.pack_forget()
        self.entry.focus_set()

    def _pump_events(self, now: float) -> None:
        while True:
            try:
                kind, value = self._events.get_nowait()
            except queue.Empty:
                return
            if kind == "text":
                self.reply.config(text=value)
            elif kind == "state":
                self._state = value
            elif kind == "speak":
                self._speak_until = now + float(value)
            elif kind == "ask":
                prompt, done, box = value
                self._pending = (prompt, done, box)
                language = self.lang()
                self.reply.config(text=prompt.strip())
                self.yes_button.config(text=t("yes_label", language))
                self.no_button.config(text=t("no_label", language))
                self.confirm_bar.pack(pady=(0, 8))
            elif kind == "armed":
                self.armed = bool(value)
                self.canvas.itemconfigure(self.mic_item, text="● MIC" if self.armed else "",
                                          fill="#ffb62e")
            elif kind == "mic":  # "on" | "paused"
                paused = value == "paused"
                self.canvas.itemconfigure(
                    self.mic_item, text="○ MIC OFF" if paused else "● MIC",
                    fill="#6b4708" if paused else "#ffb62e")
                self.armed = not paused
            elif kind == "quit":
                self.close()
                return

    # ------------------------------------------------------------ drawing

    def _read_level(self, state: str, t_s: float) -> float:
        """Microphone level while listening; a gentle synthetic pulse while Alnitak speaks."""
        if state == "listening" and self.level_source is not None:
            try:
                return max(0.0, min(1.0, float(self.level_source())))
            except Exception:  # noqa: BLE001 - a broken meter must never stop the animation
                return 0.0
        if state == "speaking":
            return 0.28 + 0.22 * abs(math.sin(t_s * 6.1)) * (0.6 + 0.4 * math.sin(t_s * 2.3))
        return 0.0

    def _effective_state(self, now: float) -> str:
        if self._state in ("listening", "thinking"):
            return self._state
        return "speaking" if now < self._speak_until else "idle"

    def _tick(self) -> None:
        if self._closed:
            return
        now = time.perf_counter()
        self._pump_events(now)
        if not self._closed:
            self._draw(now - self.t0, now)
            self.root.after(FRAME_MS, self._tick)

    def _draw(self, t_s: float, now: float) -> None:
        c, cx, cy = self.canvas, self.cx, self.cy
        state = self._effective_state(now)
        raw = self._read_level(state, t_s)
        self.voice_level = smooth_level(self.voice_level, raw)
        v = self.voice_level
        if state == "listening":
            target = 0.5 + 0.5 * v  # the sphere follows the loudness of your voice
        else:
            target = ENERGY[state] + (0.18 * math.sin(t_s * 9) if state == "speaking" else 0.0)
        self.energy += (target - self.energy) * 0.08
        e = self.energy
        p = ease_out_cubic(t_s / INTRO_SECONDS)
        if p < 1.0 or t_s < INTRO_SECONDS + 0.1:
            self.root.attributes("-alpha", self.max_alpha * min(1.0, t_s / 0.7))
        R = self.R * (0.2 + 0.8 * p) * (1 + 0.06 * self.voice_level)
        speed = 0.4 * (0.6 + e) + (1 - p) * 4.5
        g = matmul(rot_x(0.42 + 0.1 * math.sin(t_s * 0.3)), rot_y(t_s * speed))

        for curve in self.curves:
            m = matmul(g, matmul(rot_y(curve["spin"] * t_s), curve["tilt_m"]))
            radius = R * curve["radius"]
            projected = []
            for point in curve["pts"]:
                x, y, z = apply(m, point)
                s = 1.0 / (1.0 - 0.14 * z)
                projected.append((cx + radius * x * s, cy - radius * y * s, z))
            front, back = split_front_back(projected)
            light = curve["bright"] * (0.55 + 0.45 * e)
            self._set_line(curve["front_item"], front, mix(DEEP, AMBER, light))
            self._set_line(curve["back_item"], back, mix(BG_RGB, DIM, 0.55 + 0.3 * e))
            if curve["glow_item"] is not None:
                self._set_line(curve["glow_item"], front, mix(BG_RGB, DEEP, 0.28 + 0.2 * e))

        for particle in self.particles:
            m = matmul(g, rot_y(particle["spin"] * t_s + particle["phase"]))
            x, y, z = apply(m, particle["p"])
            s = 1.0 / (1.0 - 0.14 * z)
            jitter = 1 + 0.18 * v * math.sin(t_s * 8 + particle["phase"] * 3)
            px, py = cx + R * x * s * jitter, cy - R * y * s * jitter
            twinkle = 0.5 + 0.5 * math.sin(t_s * 3 + particle["phase"] * 5)
            size = particle["size"] * (0.7 + 0.5 * e) * (0.8 + 0.4 * z)
            c.coords(particle["item"], px - size, py - size, px + size, py + size)
            c.itemconfigure(particle["item"],
                            fill=mix(DIM, HOT, (0.25 + 0.5 * twinkle) * (0.5 + 0.5 * (z + 1) / 2)))

        pulse = 1 + 0.12 * math.sin(t_s * 2.4) * (0.5 + e) + (1 - p) * 0.9 + 0.35 * v
        if v > 0.02:
            ring = voice_ring_points(cx, cy, R * 1.22, v, t_s)
            c.coords(self.voice_glow, *ring)
            c.coords(self.voice_ring, *ring)
            c.itemconfigure(self.voice_glow, fill=mix(BG_RGB, DEEP, 0.3 + 0.5 * v))
            c.itemconfigure(self.voice_ring, fill=mix(AMBER, HOT, v))
        else:
            c.coords(self.voice_glow, -9, -9, -9, -9)
            c.coords(self.voice_ring, -9, -9, -9, -9)
        for index, item in enumerate(self.core):
            radius = R * (0.42, 0.31, 0.22, 0.14, 0.085, 0.04)[index] * pulse
            c.coords(item, cx - radius, cy - radius, cx + radius, cy + radius)
            c.itemconfigure(item, fill=mix(BG_RGB, HOT if index > 3 else AMBER,
                                           (0.05, 0.12, 0.28, 0.55, 0.85, 1.0)[index]
                                           * (0.65 + 0.35 * e)))
        for index, item in enumerate(self.core_arcs):
            radius = R * (0.26, 0.19, 0.12)[index] * pulse
            c.coords(item, cx - radius, cy - radius, cx + radius, cy + radius)
            direction = 1 if index % 2 == 0 else -1
            c.itemconfigure(item, start=direction * t_s * (140 + 220 * e) + index * 120)

        outer = R * 2.15
        c.coords(self.tick_ring, cx - outer, cy - outer, cx + outer, cy + outer)
        c.itemconfigure(self.tick_ring, dashoffset=int(t_s * 14 * (0.5 + e)),
                        outline=mix(BG_RGB, DEEP, 0.4 + 0.3 * e))
        outer2 = R * 2.28
        c.coords(self.thin_ring, cx - outer2, cy - outer2, cx + outer2, cy + outer2)
        for index, item in enumerate(self.arcs):
            radius = R * (1.98, 2.1, 2.36)[index]
            c.coords(item, cx - radius, cy - radius, cx + radius, cy + radius)
            direction = -1 if index % 2 else 1
            c.itemconfigure(item, start=direction * t_s * (30 + 70 * e) * (1 + index * 0.6)
                            + index * 130,
                            extent=(70, 110, 40)[index] * (0.3 + 0.7 * p))
        label = {"idle": "state_waiting" if self.armed else "state_idle",
                 "listening": "state_listening",
                 "thinking": "state_thinking", "speaking": "state_speaking"}[state]
        c.itemconfigure(self.state_text,
                        text=t(label, self.lang(), word=self.wake_word.capitalize()).upper())

    def _set_line(self, item, points, color) -> None:
        if len(points) < 2:
            self.canvas.coords(item, -9, -9, -9, -9)
            return
        flat = []
        for x, y, _z in points:
            flat.extend((x, y))
        self.canvas.coords(item, *flat)
        self.canvas.itemconfigure(item, fill=color)


BG_RGB = (4, 7, 13)


BG_RGB = (4, 7, 13)


class GuiIO:
    """Same two methods as ``ConsoleIO``; replies show in the HUD and are spoken in voice mode."""

    def __init__(self, hud: Hud, voice=None):
        self.hud, self.voice = hud, voice

    def say(self, message: str) -> None:
        message = clean(message)
        self.hud.post("text", message)
        first = message.strip().splitlines()[0] if message.strip() else ""
        self.hud.post("speak", min(8.0, 0.5 + 0.045 * len(first)))
        if self.voice is not None:
            self.voice.say(message)

    def confirm(self, prompt: str) -> bool:
        self.hud.post("text", prompt.strip())
        if self.voice is not None:
            return self.voice.confirm(prompt)
        return self.hud.ask(prompt)
