# PyInstaller recipe for the desktop app on Windows, Linux and macOS: a folder (an .app bundle on
# macOS) with the Alnitak executable and everything it needs, so the person installing it does
# not need Python. Build with packaging/build_windows.ps1, build_linux.sh or build_macos.sh.
# -*- mode: python ; coding: utf-8 -*-
import re
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

ROOT = Path(SPECPATH).parent  # noqa: F821 - defined by PyInstaller
SRC = ROOT / "src" / "alnitak"
VERSION = re.search(r'__version__ = "([^"]+)"', (SRC / "__init__.py").read_text()).group(1)
NUMBERS = tuple(int(n) for n in re.findall(r"\d+", VERSION)[:3]) + (0,)
WINDOWS, MACOS = sys.platform == "win32", sys.platform == "darwin"
LINUX = not (WINDOWS or MACOS)

# Modules loaded by name at run time, which the analysis cannot see.
if WINDOWS:
    platform_modules = ["pyttsx3.drivers.sapi5", "pynput.keyboard._win32", "pynput.mouse._win32"]
elif MACOS:
    platform_modules = ["pyttsx3.drivers.nsss", "pynput.keyboard._darwin", "pynput.mouse._darwin"]
else:
    platform_modules = ["pyttsx3.drivers.espeak", "pynput.keyboard._xorg", "pynput.mouse._xorg"]

binaries = collect_dynamic_libs("ctranslate2")
if LINUX:
    # The sounddevice wheel ships PortAudio for Windows and macOS only. Bundle the build
    # machine's copy so the AppImage does not depend on a system package.
    portaudio = sorted(Path("/usr/lib").glob("*/libportaudio.so.2*")) or \
        sorted(Path("/usr/lib").glob("libportaudio.so.2*"))
    if not portaudio:
        raise SystemExit("libportaudio2 is not installed on the build machine")
    binaries.append((str(portaudio[0]), "portaudio"))

version_info = None
if WINDOWS:
    from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo,
                                                     StringStruct, StringTable, VarFileInfo,
                                                     VarStruct, VSVersionInfo)

    version_info = VSVersionInfo(
        ffi=FixedFileInfo(filevers=NUMBERS, prodvers=NUMBERS),
        kids=[
            StringFileInfo([StringTable("040904B0", [
                StringStruct("CompanyName", "cr4ck3r-ssh"),
                StringStruct("FileDescription", "Alnitak desktop assistant"),
                StringStruct("FileVersion", VERSION),
                StringStruct("InternalName", "Alnitak"),
                StringStruct("LegalCopyright", "Apache-2.0"),
                StringStruct("OriginalFilename", "Alnitak.exe"),
                StringStruct("ProductName", "Alnitak"),
                StringStruct("ProductVersion", VERSION),
            ])]),
            VarFileInfo([VarStruct("Translation", [1033, 1200])]),
        ],
    )

a = Analysis(  # noqa: F821
    [str(ROOT / "packaging" / "launcher.py")],
    pathex=[str(ROOT / "src")],
    binaries=binaries,
    datas=[(str(SRC / "assets"), "alnitak/assets")] + collect_data_files("faster_whisper"),
    hiddenimports=["pyttsx3.drivers"] + platform_modules
    + collect_submodules("huggingface_hub"),  # the model download imports these lazily
    # yaml stays: huggingface_hub needs it. PIL is only used by the development scripts.
    excludes=["PIL", "pytest", "IPython", "matplotlib", "tkinter.test"],
    noarchive=False,
)
pyz = PYZ(a.pure)  # noqa: F821
exe = EXE(  # noqa: F821
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="Alnitak",
    icon=str(SRC / "assets" / ("alnitak.ico" if WINDOWS else "alnitak.png")),
    version=version_info,
    console=False,  # no black terminal window
    upx=False,      # packed executables look suspicious to antivirus programs
)
coll = COLLECT(exe, a.binaries, a.datas, name="Alnitak", upx=False)  # noqa: F821

if MACOS:
    app = BUNDLE(  # noqa: F821
        coll,
        name="Alnitak.app",
        icon=str(SRC / "assets" / "alnitak.png"),  # converted to .icns (needs Pillow at build)
        bundle_identifier="io.github.cr4ck3r-ssh.alnitak",
        version=VERSION,
        info_plist={
            "CFBundleName": "Alnitak",
            "CFBundleDisplayName": "Alnitak",
            "CFBundleShortVersionString": VERSION,
            "LSMinimumSystemVersion": "12.0",
            "NSHighResolutionCapable": True,
            # Shown by macOS when Alnitak first asks for the microphone.
            "NSMicrophoneUsageDescription":
                "Alnitak listens only while you hold the talk key or the ● button (or, if you "
                "turn it on, for its wake word). Audio never leaves this Mac.",
        },
    )
