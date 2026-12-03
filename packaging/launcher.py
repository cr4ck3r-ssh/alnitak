"""Entry point of the frozen app (PyInstaller). Same as the alnitak-app command."""

import sys

if sys.platform.startswith("linux") and getattr(sys, "frozen", False):
    # sounddevice finds PortAudio with ctypes.util.find_library, which only looks at the system.
    # Point it at the copy bundled in the AppImage (see packaging/alnitak.spec).
    import ctypes.util
    from pathlib import Path

    _bundled = sorted((Path(sys._MEIPASS) / "portaudio").glob("libportaudio.so*"))
    _find_library = ctypes.util.find_library

    def _find(name, _original=_find_library):
        if name == "portaudio" and _bundled:
            return str(_bundled[0])
        return _original(name)

    ctypes.util.find_library = _find

from alnitak.app import main  # noqa: E402

raise SystemExit(main())
