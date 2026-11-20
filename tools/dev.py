"""Install project tools and configure the host compiler environment."""
import hashlib
import json
import os
import platform
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".tools"
VERSIONS = json.loads((ROOT / "tools/versions.json").read_text())
ENV = os.environ.copy()
WINDOWS = sys.platform == "win32"
PROFILE = ENV.get("CPPKITS_PROFILE", "msvc" if WINDOWS else "native")
if ENV.get("CPPKITS_LINKAGE") == "dll" and not PROFILE.endswith("-dll"):
    PROFILE += "-dll"


def run(*args, capture=False):
    print("+", " ".join(map(str, args)), flush=True)
    return subprocess.run(
        list(map(str, args)), cwd=ROOT, env=ENV, check=True,
        text=True, stdout=subprocess.PIPE if capture else None,
    ).stdout


def prepare():
    TOOLS.mkdir(exist_ok=True)
    repo = TOOLS / "vcpkg"
    if not (repo / ".git").exists():
        run("git", "init", repo)
        run("git", "-C", repo, "remote", "add", "origin",
            "https://github.com/microsoft/vcpkg.git")
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    if head != VERSIONS["vcpkg"]:
        run("git", "-C", repo, "fetch", "--depth=1", "origin", VERSIONS["vcpkg"])
        run("git", "-C", repo, "checkout", "--detach", VERSIONS["vcpkg"])
    tool_stamp = TOOLS / "vcpkg-version.txt"
    if (not (repo / ("vcpkg.exe" if WINDOWS else "vcpkg")).exists() or not tool_stamp.exists()
            or tool_stamp.read_text() != VERSIONS["vcpkg"]):
        if WINDOWS:
            run("cmd.exe", "/d", "/c", str(repo / "bootstrap-vcpkg.bat"), "-disableMetrics")
        else:
            run("sh", repo / "bootstrap-vcpkg.sh", "-disableMetrics")
        tool_stamp.write_text(VERSIONS["vcpkg"])
    install_clice()


def install_clice():
    TOOLS.mkdir(exist_ok=True)
    system = {"win32": "win", "linux": "linux", "darwin": "osx"}.get(sys.platform)
    arch = platform.machine().lower()
    arch = "64" if arch in ("amd64", "x86_64") else "arm64" if arch in ("arm64", "aarch64") else arch
    if system == "linux" and arch == "arm64":
        arch = "aarch64"
    host = f"{system}-{arch}"
    spec = VERSIONS["clice"]["platforms"].get(host)
    if spec is None:
        raise RuntimeError(f"Unsupported clice platform: {host}")
    dest = TOOLS / "clice" / host
    executable = dest / "clice/bin" / ("clice.exe" if WINDOWS else "clice")
    stamp = dest / "archive-sha256.txt"
    if (stamp.exists() and stamp.read_text() == spec["sha256"]
            and executable.exists()):
        return
    archive = TOOLS / ("clice.zip" if WINDOWS else spec["url"].rsplit("/", 1)[1])
    if not archive.exists() or hashlib.sha256(archive.read_bytes()).hexdigest() != spec["sha256"]:
        prefix = ENV.get("CPPKITS_GITHUB_PREFIX", "")
        run("curl.exe" if WINDOWS else "curl", "-fL", "--retry", "2", "--connect-timeout", "15",
            "--max-time", "180", prefix + spec["url"], "-o", archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != spec["sha256"]:
        raise RuntimeError("clice SHA256 mismatch")
    dest.mkdir(parents=True, exist_ok=True)
    if WINDOWS:
        with zipfile.ZipFile(archive) as z:
            for member in z.namelist():
                if not (dest / member).resolve().is_relative_to(dest.resolve()):
                    raise RuntimeError("Unsafe archive path")
            z.extractall(dest)
    else:
        with tarfile.open(archive) as archive_file:
            archive_file.extractall(dest, filter="data")
    if not executable.is_file():
        raise RuntimeError(f"clice executable missing from archive: {executable}")
    stamp.write_text(spec["sha256"])


def compiler_env():
    if PROFILE == "native":
        if WINDOWS:
            raise RuntimeError("Use the msvc profile on Windows")
        if not shutil.which(ENV.get("CXX", "c++")):
            raise RuntimeError("Install a C++ compiler (GCC/Clang on Linux, Xcode Command Line Tools on macOS)")
        return
    if not WINDOWS:
        raise RuntimeError(f"Profile {PROFILE} currently requires a Windows host; use native")
    if PROFILE.startswith("xclang"):
        prefix = Path(ENV["CONDA_PREFIX"])
        candidates = list(prefix.glob("**/lib/cmake/xclang/toolchain.cmake"))
        if not candidates:
            raise RuntimeError("xclang CMake toolchain not found; select an xclang environment")
        ENV["CPPKITS_XCLANG_TOOLCHAIN"] = str(candidates[0])
        if PROFILE == "xclang-linux":
            from linux_runtime import ensure_runtime
            runtime, identity = ensure_runtime(ROOT, candidates[0].parents[3], ENV)
            ENV["CPPKITS_LINUX_RUNTIME"] = runtime.as_posix()
            ENV["CPPKITS_LINUX_RUNTIME_ID"] = identity
        return
    vswhere = Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft Visual Studio/Installer/vswhere.exe"
    if not vswhere.exists():
        raise RuntimeError("Install Visual Studio Build Tools with Desktop development with C++")
    installation = run(vswhere, "-latest", "-products", "*", "-requires",
                       "Microsoft.VisualStudio.Component.VC.Tools.x86.x64",
                       "-property", "installationPath", capture=True).strip()
    if not installation:
        raise RuntimeError("MSVC x64 toolchain is missing")
    bat = Path(installation) / "Common7/Tools/VsDevCmd.bat"
    command = f'""{bat}" -no_logo -arch=x64 -host_arch=x64 >nul && set"'
    result = subprocess.run("cmd.exe /d /s /c " + command, capture_output=True,
                            text=True, check=True, env=ENV)
    for line in result.stdout.splitlines():
        key, sep, value = line.partition("=")
        if sep and key:
            ENV[key] = value


def configure():
    prepare()
    compiler_env()
    runtime_id = ENV.get("CPPKITS_LINUX_RUNTIME_ID")
    stamp = ROOT / "build" / PROFILE / ".cppkits-runtime-id"
    refresh = runtime_id and (not stamp.exists() or stamp.read_text() != runtime_id)
    run("cmake", *(["--fresh"] if refresh else []), "--preset", PROFILE)
    if runtime_id:
        stamp.write_text(runtime_id)


def build():
    configure()
    run("cmake", "--build", ROOT / "build" / PROFILE)


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else "doctor"
    if action == "doctor":
        for tool in ("python", "cmake", "ninja", "git", "pre-commit"):
            print(f"{tool}: {shutil.which(tool)}")
        print(f"profile: {PROFILE}")
        compiler_env()
        return
    if action == "install-clice":
        install_clice()
        return
    if action in ("setup", "configure"):
        configure()
        if action == "setup":
            if (ROOT / ".git").exists():
                run("pre-commit", "install")
            else:
                print("No Git repository: hooks skipped. Run setup again after git init.")
    elif action in ("build", "test"):
        build()
        if action == "test":
            if PROFILE == "xclang-linux":
                distro = ENV.get("CPPKITS_WSL_DISTRO", "Ubuntu")
                linux_build = run("wsl.exe", "-d", distro, "--exec", "wslpath",
                                  "-a", (ROOT / "build" / PROFILE).as_posix(), capture=True).strip()
                output = run("wsl.exe", "-d", distro, "--exec", linux_build + "/hello",
                             capture=True)
                print(output, end="")
                if output.strip() != "Hello, modern C++!":
                    raise RuntimeError("Cross-compiled program returned unexpected output")
            else:
                run("ctest", "--test-dir", ROOT / "build" / PROFILE,
                    "--output-on-failure")
    else:
        raise RuntimeError(f"Unknown task: {action}")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)

