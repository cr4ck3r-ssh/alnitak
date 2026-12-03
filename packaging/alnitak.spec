# PyInstaller recipe for the Windows app: a folder with Alnitak.exe and everything it needs,
# so the person installing it does not need Python. Build with packaging/build_windows.ps1.
# -*- mode: python ; coding: utf-8 -*-
import re
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules
from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct,
                                                 StringTable, VarFileInfo, VarStruct,
                                                 VSVersionInfo)

ROOT = Path(SPECPATH).parent  # noqa: F821 - defined by PyInstaller
SRC = ROOT / "src" / "alnitak"
VERSION = re.search(r'__version__ = "([^"]+)"', (SRC / "__init__.py").read_text()).group(1)
NUMBERS = tuple(int(n) for n in re.findall(r"\d+", VERSION)[:3]) + (0,)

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
    binaries=collect_dynamic_libs("ctranslate2"),
    datas=[(str(SRC / "assets"), "alnitak/assets")] + collect_data_files("faster_whisper"),
    hiddenimports=[
        "pyttsx3.drivers", "pyttsx3.drivers.sapi5",   # text to speech (loaded by name)
        "pynput.keyboard._win32", "pynput.mouse._win32",  # the talk key (loaded by platform)
    ] + collect_submodules("huggingface_hub"),  # the model download imports these lazily
    # yaml stays: huggingface_hub needs it. PIL is only used by the development scripts.
    excludes=["PIL", "pytest", "IPython", "matplotlib", "tkinter.test"],
    noarchive=False,
)
pyz = PYZ(a.pure)  # noqa: F821
exe = EXE(  # noqa: F821
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="Alnitak",
    icon=str(SRC / "assets" / "alnitak.ico"),
    version=version_info,
    console=False,  # no black terminal window
    upx=False,      # packed executables look suspicious to antivirus programs
)
coll = COLLECT(exe, a.binaries, a.datas, name="Alnitak", upx=False)  # noqa: F821
