"""Run a cross-compiled CMake target in WSL, preserving its arguments and exit code."""
import os
from pathlib import Path
import subprocess
import sys


def main(*args):
    wsl = ["wsl.exe", "-d", os.environ.get("CPPKITS_WSL_DISTRO", "Ubuntu"), "--exec"]
    if args[:1] == ("--library-dir",):
        _, libdir, *args = args
        os.environ["LD_LIBRARY_PATH"] = os.pathsep.join(filter(None, (os.environ.get("LD_LIBRARY_PATH"), libdir)))
    command = []
    for arg in args:
        path = Path(arg)
        if path.is_absolute():
            arg = subprocess.check_output(
                [*wsl, "wslpath", "-a", path.as_posix()], text=True, encoding="utf-8"
            ).rstrip("\r\n")
        command.append(arg)
    return subprocess.call([*wsl, *command])


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
