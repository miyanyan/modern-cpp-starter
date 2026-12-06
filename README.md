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

Set the project name once, then build and run the example from the repository root.

```sh
pixi run init my-app
pixi run --locked start
```

Use `pixi run init` without an argument to use the checkout directory name.
The first build installs the tools and builds the example with fmt. It prints
`Hello, modern C++!`. Edit [src/main.cpp](src/main.cpp) and run the command again.

## Development

| Command | Purpose |
| --- | --- |
| `pixi run setup` | Generate the compilation database and install the Git pre-commit hook |
| `pixi run build` | Build the project |
| `pixi run test` | Build and run the tests |
| `pixi run fmt` | Format C++ sources and headers |
| `pixi run fmt --check` | Check formatting |
| `pixi run lint` | Generate the compilation database and run clang-tidy checks with clice |
| `pixi run check` | Check formatting and run static analysis |

On pushes and pull requests, GitHub Actions runs the configured pre-commit hooks
on all tracked files on Ubuntu and shows the diff if a hook changes files.
Lint, builds, and tests run on Windows, Ubuntu, and macOS. See the [workflows](.github/workflows).

## Make it your own

- The workspace name in `pixi.toml` names the CMake project, executable, and `dist/<name>-template.zip`.
- Register tests with `add_test(NAME ... COMMAND <executable-target> ...)`. The native and WSL tasks both run CTest. The cross-build runs Linux executables in WSL Ubuntu by default. Set `CPPKITS_WSL_DISTRO` to select another distribution.
- Add C++ libraries to `vcpkg.json` and link them in `CMakeLists.txt`. The `fmt::fmt` target is a working example.
- Set `VCPKG_ROOT` to use an existing vcpkg installation whose ports support the project's `builtin-baseline`. When unset, the build installs the pinned version in `.tools/vcpkg`.
- On Windows, try the experimental xclang builds with `pixi run -e xclang test`, or cross-compile for Linux and test it in WSL Ubuntu with `pixi run -e xclang-linux test-linux`.
