"""Small Windows-first template adapter; dependencies remain owned by pixi/vcpkg."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".tools"
VERSIONS = json.loads((ROOT / "tools/versions.json").read_text())
ENV = os.environ.copy()
PROFILE = "xclang" if ENV.get("PIXI_ENVIRONMENT_NAME") == "xclang" else "msvc"
if ENV.get("CPPKITS_LINKAGE") == "dll":
    PROFILE += "-dll"
PROFILE = ENV.get("CPPKITS_PROFILE", PROFILE)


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
    if (not (repo / "vcpkg.exe").exists() or not tool_stamp.exists()
            or tool_stamp.read_text() != VERSIONS["vcpkg"]):
        run("cmd.exe", "/d", "/c", str(repo / "bootstrap-vcpkg.bat"),
            "-disableMetrics")
        tool_stamp.write_text(VERSIONS["vcpkg"])
    install_clice()


def install_clice():
    TOOLS.mkdir(exist_ok=True)
    dest = TOOLS / "clice"
    spec = VERSIONS["clice"]
    stamp = dest / "archive-sha256.txt"
    if (stamp.exists() and stamp.read_text() == spec["sha256"]
            and list(dest.glob("**/clice.exe"))):
        return
    archive = TOOLS / "clice.zip"
    if not archive.exists() or hashlib.sha256(archive.read_bytes()).hexdigest() != spec["sha256"]:
        prefix = ENV.get("CPPKITS_GITHUB_PREFIX", "")
        run("curl.exe", "-fL", "--retry", "2", "--connect-timeout", "15",
            "--max-time", "180", prefix + spec["url"], "-o", archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != spec["sha256"]:
        raise RuntimeError("clice SHA256 mismatch")
    with zipfile.ZipFile(archive) as z:
        for member in z.namelist():
            if not (dest / member).resolve().is_relative_to(dest.resolve()):
                raise RuntimeError("Unsafe archive path")
        z.extractall(dest)
    stamp.write_text(spec["sha256"])


def clice():
    return next((TOOLS / "clice").glob("**/clice.exe"))


def compiler_env():
    if PROFILE.startswith("xclang"):
        if ENV.get("PIXI_ENVIRONMENT_NAME") != "xclang":
            raise RuntimeError("Select the xclang environment with pixi run -e xclang")
        prefix = Path(ENV["CONDA_PREFIX"])
        candidates = list(prefix.glob("**/lib/cmake/xclang/toolchain.cmake"))
        if not candidates:
            raise RuntimeError("xclang CMake toolchain not found")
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
    if action == "format-files":
        if not sys.argv[2:]:
            return
        install_clice()
        run(clice(), "format", *sys.argv[2:], "--workspace", ROOT)
        return
    if action in ("fmt", "check", "lint"):
        configure()
        if action in ("fmt", "check"):
            run(clice(), "format", "src", "tests", "--workspace", ROOT,
                "--configuration", PROFILE, *([] if action == "fmt" else ["--check"]))
        if action in ("lint", "check"):
            run(clice(), "lint", "--workspace", ROOT, "--configuration", PROFILE)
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

