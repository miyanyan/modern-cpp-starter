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
The name also determines the executable name and the `dist/<name>-template.zip` archive.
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

| To change | Where |
| --- | --- |
| Entry point, source files, or C++ standard | Edit `SOURCES` or `CXX_STANDARD` in [CMakeLists.txt](CMakeLists.txt). |
| C++ dependencies | Add the port to [vcpkg.json](vcpkg.json), then add its `find_package` call and target to `LIBRARIES` in CMake. |
| Tests or target-specific settings | Use `add_test()` or `add_subdirectory(tests)` after `cppkits_add_app`. The application target is `${app_target}`. |
| Project name, development tools, or commands | Use `pixi run init` for the name. Edit dependencies and tasks in [pixi.toml](pixi.toml). |

Keep sources in `src/`, headers in `include/`, and tests in `tests/` to include
them in formatting and template archives. The built-in presets, toolchains, runtime deployment, and
`start` target live in [`.cppkits/`](.cppkits/). Add project-specific presets to
the root `CMakePresets.json`. Native and WSL builds both run tests registered with CMake.

- Set `VCPKG_ROOT` to use an existing vcpkg installation whose ports support the project's `builtin-baseline`. When unset, the build installs the pinned version in `.tools/vcpkg`.
- On Windows, try the experimental xclang builds with `pixi run -e xclang test`, or cross-compile for Linux and test in WSL Ubuntu with `pixi run -e xclang-linux test-linux`. Set `CPPKITS_WSL_DISTRO` to select another distribution.
