"""Test safety net: no test may touch the real computer.

Alnitak controls windows, the clipboard, the volume and the browser. A test that forgets to replace
one of those would change the developer's real system (this happened once: a hostile-input test
overwrote the real clipboard). Every such function raises here unless the test replaces it first.
The exception derives from BaseException so the assistant's own `except Exception` cannot hide it.
"""

import pytest

from alnitak import platform_ops


class RealSystemTouched(BaseException):
    pass


def _blocked(name):
    def blocked(*_args, **_kwargs):
        raise RealSystemTouched(f"a test tried to use the real system: {name}. "
                                f"Replace it with monkeypatch first.")
    return blocked


@pytest.fixture(autouse=True)
def no_real_system_access(monkeypatch):
    for name in ("clipboard_get", "clipboard_set", "window_action", "volume", "open_path",
                 "launch"):
        monkeypatch.setattr(platform_ops, name, _blocked(f"platform_ops.{name}"))
    monkeypatch.setattr(platform_ops.webbrowser, "open", _blocked("webbrowser.open"))
