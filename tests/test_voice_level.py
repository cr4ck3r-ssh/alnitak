import math

import pytest

from alnitak import hud
from alnitak.voice import rms_to_level


def test_rms_to_level_is_a_clamped_decibel_scale():
    assert rms_to_level(0) == 0.0 and rms_to_level(-1) == 0.0 and rms_to_level(1e-7) == 0.0
    assert rms_to_level(0.00316) == pytest.approx(0.0, abs=0.01)  # about -50 dB: silence
    assert rms_to_level(0.0316) == pytest.approx(0.5, abs=0.01)    # -30 dB: normal speech
    assert rms_to_level(0.316) == pytest.approx(1.0, abs=0.01)     # -10 dB: loud
    assert rms_to_level(5.0) == 1.0
    samples = [rms_to_level(10 ** (-d / 20)) for d in range(60, 0, -5)]
    assert samples == sorted(samples)  # louder never reads lower


def test_smoothing_rises_fast_and_falls_slowly():
    level = 0.0
    level = hud.smooth_level(level, 1.0)
    assert level == pytest.approx(0.6)
    rising = level
    for _ in range(5):
        level = hud.smooth_level(level, 0.0)
    assert 0.2 < level < rising  # still decaying after five frames, not snapped to zero
    for _ in range(200):
        level = hud.smooth_level(level, 0.0)
    assert level < 0.001
    assert hud.smooth_level(0.5, 7.0) <= 1.0 and hud.smooth_level(0.5, -3.0) >= 0.0


def test_voice_ring_is_a_closed_circle_at_rest_and_ripples_with_level():
    cx, cy, radius = 100.0, 80.0, 50.0
    quiet = hud.voice_ring_points(cx, cy, radius, 0.0, 1.3)
    assert len(quiet) == 2 * 97  # n + 1 points: the loop is closed
    assert quiet[:2] == pytest.approx(quiet[-2:])
    for x, y in zip(quiet[::2], quiet[1::2]):
        assert math.hypot(x - cx, y - cy) == pytest.approx(radius)
    loud = hud.voice_ring_points(cx, cy, radius, 1.0, 1.3)
    radii = [math.hypot(x - cx, y - cy) for x, y in zip(loud[::2], loud[1::2])]
    assert max(radii) - min(radii) > 0.1 * radius  # clearly deformed
    assert min(radii) >= radius * 0.7 and max(radii) <= radius * 1.3  # but bounded
    mid = hud.voice_ring_points(cx, cy, radius, 0.4, 1.3)
    mid_radii = [math.hypot(x - cx, y - cy) for x, y in zip(mid[::2], mid[1::2])]
    assert max(mid_radii) - min(mid_radii) < max(radii) - min(radii)


def test_recorder_level_follows_audio_blocks():
    np = pytest.importorskip("numpy")
    from alnitak.voice import Recorder

    recorder = Recorder()
    silence = np.zeros((1024, 1), dtype="float32")
    recorder._callback(silence, 1024, None, None)
    assert recorder.level == 0.0
    speech = (0.05 * np.sin(np.linspace(0, 200, 1024))).astype("float32").reshape(-1, 1)
    recorder._callback(speech, 1024, None, None)
    assert 0.4 < recorder.level < 0.8
    shout = (0.5 * np.sin(np.linspace(0, 200, 1024))).astype("float32").reshape(-1, 1)
    recorder._callback(shout, 1024, None, None)
    assert recorder.level > 0.9
