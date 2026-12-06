"""Set the workspace name used by CMake and the template archive."""
import argparse
from pathlib import Path
import re
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", nargs="?", help="Project name (defaults to the checkout directory)")
    args = parser.parse_args()
    current = tomllib.loads((ROOT / "pixi.toml").read_text(encoding="utf-8"))["workspace"]["name"]
    name = args.name
    if name is None:
        name = current
        if current == "modern-cpp-starter":
            name = re.sub(r"[^a-z0-9_-]+", "-", ROOT.name.lower()).strip("-_")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name):
        parser.error("Use lowercase letters, digits, hyphens or underscores, starting with a letter or digit.")
    if name in {"con", "prn", "aux", "nul"} or re.fullmatch(r"(com|lpt)[1-9]", name):
        parser.error(f"{name!r} is a reserved executable name on Windows.")
    if name != current:
        subprocess.run(["pixi", "workspace", "name", "set", name], cwd=ROOT, check=True)
    print(f"Project name: {name}")


if __name__ == "__main__":
    main()
