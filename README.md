# Modern C++ Starter

A C++20 project template for Windows, Linux, and macOS. Build with CMake and
Ninja, manage C++ libraries with vcpkg, and format and lint with clice. Pixi
locks the development tools used locally and in CI.

## Quick start

[Create a repository from this template](https://github.com/miyanyan/modern-cpp-starter/generate)
and clone it. Install [Pixi](https://pixi.sh) and the tools for your platform.

| Platform | Requirements |
| --- | --- |
| Windows x64 | Visual Studio Build Tools with the **Desktop development with C++** workload and Windows SDK |
| Linux (glibc) | GCC or Clang, development headers, `curl`, `zip`, `unzip`, `tar`, and `pkg-config` |
| macOS | Xcode Command Line Tools (`xcode-select --install`) |

Build and run the example from the repository root.

```sh
pixi run --locked start
```

The first run installs the tools and builds the example with fmt. It prints
`Hello, modern C++!`. Edit [src/main.cpp](src/main.cpp) and run the command again.

## Development

| Command | Purpose |
| --- | --- |
| `pixi run setup` | Generate the compilation database and install the Git pre-commit hook |
| `pixi run build` | Build the project |
| `pixi run test` | Build and run the tests |
| `pixi run fmt` | Format C++ sources and headers |
| `pixi run check` | Check formatting and run static analysis |

CI checks formatting once on Ubuntu and runs the build, tests, and lint on
Windows, Ubuntu, and macOS. See the [CI workflow](.github/workflows/ci.yml).

Other Pixi projects can reuse either check by adding a job to their workflow.
The caller provides a `pixi.lock` and the corresponding task (`fmt --check` or
`lint` with clice). Lint defaults to Ubuntu. Set `with.runner` to select another OS.

```yaml
jobs:
  format:
    uses: miyanyan/modern-cpp-starter/.github/workflows/format.yml@main
  lint:
    uses: miyanyan/modern-cpp-starter/.github/workflows/lint.yml@main
```

## Make it your own

- Set the project name in `CMakeLists.txt`, `pixi.toml`, and `vcpkg.json`.
- Add C++ libraries to `vcpkg.json` and link them in `CMakeLists.txt`. The `fmt::fmt` target is a working example.
- Set `VCPKG_ROOT` to use an existing vcpkg installation whose ports support the project's `builtin-baseline`. When unset, the build installs the pinned version in `.tools/vcpkg`.
- On Windows, try the experimental xclang builds with `pixi run -e xclang test`, or cross-compile for Linux and test it in WSL Ubuntu with `pixi run -e xclang-linux test-linux`.
