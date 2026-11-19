"""Run the cross-built ELF from an isolated directory in WSL."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
source = ROOT / "build/xclang-linux"
reader = ROOT / ".pixi/envs/xclang/opt/xclang/bin/llvm-readelf.exe"
info = subprocess.check_output([str(reader), "-h", "-d", str(source / "hello")], text=True)
for expected in ("ELF64", "X86-64", "Shared library: [libfmtd.so.12]", "[$ORIGIN]"):
    if expected not in info:
        raise RuntimeError(f"Missing ELF property: {expected}")
isolated = Path(tempfile.mkdtemp(prefix="runtime-linux-", dir=ROOT / ".tools"))
shutil.copy2(source / "hello", isolated)
for runtime in ("libc++.so.1", "libc++abi.so.1", "libunwind.so.1"):
    shutil.copy2(source / runtime, isolated)
wsl = ["wsl.exe", "-d", os.environ.get("CPPKITS_WSL_DISTRO", "Ubuntu"), "--exec"]
linux_dir = subprocess.check_output(wsl + ["wslpath", "-a", isolated.as_posix()], text=True).strip()
command = wsl + ["env", "-u", "LD_LIBRARY_PATH", "-u", "LD_PRELOAD", linux_dir + "/hello"]
missing = subprocess.run(command, text=True, capture_output=True, timeout=20)
if missing.returncode == 0 or "libfmtd.so.12" not in missing.stderr:
    raise RuntimeError(f"Expected missing shared library: {missing}")
shutil.copy2(source / "libfmtd.so.12", isolated)
restored = subprocess.run(command, text=True, capture_output=True, timeout=20, check=True)
if restored.stdout.strip() != "Hello, modern C++!":
    raise RuntimeError(f"Unexpected output: {restored.stdout!r}")
print("PASS Windows -> Linux x64: ELF imports fmt .so; fails without .so; runs with .so in WSL")
