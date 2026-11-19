"""Prove PE imports and runtime dependency on the deployed fmt DLLs."""
import ctypes
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
reader = ROOT / ".pixi/envs/xclang/opt/xclang/bin/llvm-readobj.exe"
ctypes.windll.kernel32.SetErrorMode(0x8003)  # No modal missing-DLL dialogs.
for profile, library in (("msvc-dll", "fmtd.dll"), ("xclang-dll", "libfmtd.dll")):
    source = ROOT / "build" / profile
    imports = subprocess.check_output(
        [str(reader), "--coff-imports", str(source / "hello.exe")], text=True)
    if f"Name: {library}" not in imports:
        raise RuntimeError(f"{profile} does not import {library}")
    isolated = Path(tempfile.mkdtemp(prefix=f"runtime-{profile}-", dir=ROOT / ".tools"))
    shutil.copy2(source / "hello.exe", isolated)
    env = os.environ.copy()
    env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
    missing = subprocess.run([str(isolated / "hello.exe")], cwd=isolated,
                             env=env, capture_output=True, timeout=15)
    if missing.returncode != 0xC0000135:
        raise RuntimeError(f"Expected DLL_NOT_FOUND, got {missing.returncode:#x}")
    for dll in source.glob("*.dll"):
        shutil.copy2(dll, isolated)
    restored = subprocess.run([str(isolated / "hello.exe")], cwd=isolated,
                              env=env, capture_output=True, text=True, timeout=15, check=True)
    if restored.stdout.strip() != "Hello, modern C++!":
        raise RuntimeError(f"Unexpected output: {restored.stdout!r}")
    print(f"PASS {profile}: imports {library}; fails without DLL; runs with DLL")
