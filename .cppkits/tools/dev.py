"""Prepare the development environment and remember the user's CMake preset."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(os.environ.get("PIXI_PROJECT_ROOT", ".")).resolve()
TOOLS = ROOT / ".tools"
WINDOWS = sys.platform == "win32"
SELECTION = TOOLS / "environments" / os.environ.get("PIXI_ENVIRONMENT_NAME", "default") / "preset"


def selected_preset():
    if SELECTION.is_file():
        return SELECTION.read_text(encoding="utf-8")
    return os.environ.get("CPPKITS_PROFILE", "dev")


def run(*args):
    print("+", " ".join(map(str, args)), flush=True)
    subprocess.run(list(map(str, args)), cwd=ROOT, check=True)


def prepare_vcpkg():
    executable = "vcpkg.exe" if WINDOWS else "vcpkg"
    managed = TOOLS / "vcpkg"
    repo = (ROOT / Path(os.environ.get("VCPKG_ROOT") or managed).expanduser()).resolve()
    if repo != managed.resolve():
        for path in (repo / executable, repo / "scripts/buildsystems/vcpkg.cmake"):
            if not path.is_file():
                raise RuntimeError(f"Invalid VCPKG_ROOT: missing {path}")
        if not os.access(repo / executable, os.X_OK):
            raise RuntimeError(f"Invalid VCPKG_ROOT: cannot execute {repo / executable}")
        return repo

    baseline = json.loads((ROOT / "vcpkg.json").read_text(encoding="utf-8")).get("builtin-baseline")
    if not baseline:
        raise RuntimeError("Set builtin-baseline in vcpkg.json or point VCPKG_ROOT to a bootstrapped vcpkg checkout.")
    TOOLS.mkdir(exist_ok=True)
    if not (repo / ".git").exists():
        run("git", "init", repo)
        run("git", "-C", repo, "remote", "add", "origin",
            "https://github.com/microsoft/vcpkg.git")
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    if head != baseline:
        run("git", "-C", repo, "fetch", "--depth=1", "origin", baseline)
        run("git", "-C", repo, "checkout", "--detach", baseline)
    tool_stamp = TOOLS / "vcpkg-version.txt"
    if (not (repo / executable).exists() or not tool_stamp.exists()
            or tool_stamp.read_text() != baseline):
        if WINDOWS:
            run("cmd.exe", "/d", "/c", str(repo / "bootstrap-vcpkg.bat"), "-disableMetrics")
        else:
            run("sh", repo / "bootstrap-vcpkg.sh", "-disableMetrics")
        tool_stamp.write_text(baseline)
    return repo.resolve()


def check_compiler():
    if toolchain := os.environ.get("CPPKITS_XCLANG_TOOLCHAIN"):
        if not Path(toolchain).is_file():
            raise RuntimeError("The xclang CMake toolchain is missing")
    elif WINDOWS and not shutil.which("cl"):
        raise RuntimeError("Install Visual Studio Build Tools with Desktop development with C++ and the Windows SDK")
    elif not WINDOWS and not shutil.which(os.environ.get("CXX", "c++")):
        raise RuntimeError("Install a C++ compiler (GCC/Clang on Linux, Xcode Command Line Tools on macOS)")


def prepare_environment():
    check_compiler()
    if (ROOT / "vcpkg.json").is_file():
        print(f"Using vcpkg at {prepare_vcpkg()}", flush=True)
    if os.environ.get("CPPKITS_LINUX_RUNTIME"):
        from linux_runtime import ensure_runtime
        ensure_runtime()


def configure(*cmake_args):
    # The optional first argument selects a preset; forward flags such as --fresh.
    explicit = cmake_args and not cmake_args[0].startswith("-")
    if explicit:
        preset, *cmake_args = cmake_args
    else:
        preset = selected_preset()
    if any(arg == "--preset" or arg.startswith("--preset=") for arg in cmake_args):
        raise RuntimeError("Pass the preset as the first argument: pixi run config <preset>")
    run("cmake", "--preset", preset, *cmake_args)
    if explicit:
        SELECTION.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=SELECTION.parent, delete=False) as tmp:
            tmp.write(preset)
        os.replace(tmp.name, SELECTION)


def main():
    action, *args = sys.argv[1:] or ["doctor"]
    if action == "prepare":
        prepare_environment()
    elif action == "configure":
        configure(*args)
    elif action == "preset":
        print(selected_preset())
    elif action == "doctor":
        for tool in ("python", "cmake", "ninja", "git", "pre-commit"):
            print(f"{tool}: {shutil.which(tool)}")
        print(f"vcpkg: {os.environ.get('VCPKG_ROOT') or TOOLS / 'vcpkg'}")
        print(f"preset: {selected_preset()}")
        check_compiler()
    elif action == "hooks":
        if (ROOT / ".git").exists():
            run("pre-commit", "install")
        else:
            print("Run setup again after git init to install the hooks.")
    else:
        raise RuntimeError(f"Unknown action: {action}")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
