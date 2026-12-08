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

Set the project name and run its tests from the repository root.

```sh
pixi run init my-app
pixi run --locked test
```

On a new checkout, `pixi run init` uses the directory name by default. It sets the
Pixi workspace name and updates the matching literal `project(...)` name in CMake.
The native build uses the `dev` preset. Run the sample from `build/dev/bin/my-app.exe`
on Windows or `./build/dev/bin/my-app` on Linux and macOS.

## Development

Edit the `configure`, `build` and `test` tasks in [pixi.toml](pixi.toml) to suit
your project. Configure prepares vcpkg at the `builtin-baseline` in `vcpkg.json`.
On Windows the native Pixi environment activates MSVC, including in `pixi shell`.
Build and test use the named CMake and CTest presets in [CMakePresets.json](CMakePresets.json).
Set the build directory, targets and test filters there. For example,
`pixi run build --target example` builds one target and `pixi run test -R my-app`
runs tests matching the initialized name.

| Command | Purpose |
| --- | --- |
| `pixi run configure` | Prepare dependencies and configure the project |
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
| Targets, sources, or C++ standard | Edit [CMakeLists.txt](CMakeLists.txt) using `add_executable()`, `add_library()`, and `target_compile_features()`. |
| C++ dependencies | Add the port to [vcpkg.json](vcpkg.json) and link its imported target with `target_link_libraries()`. |
| Tests | Register them with `add_test()` or add a test directory with `add_subdirectory(tests)`. |
| Project name, development tools, or commands | Use `pixi run init` for the name. Edit dependencies and tasks in [pixi.toml](pixi.toml). |

For an existing project, keep its CMake targets, vcpkg manifest and Pixi workspace.
The three basic tasks can use its own `dev` configure, build and test presets.
With a `pyproject.toml`, place the Pixi settings under `[tool.pixi.*]`. Keep the
project's own `pixi.lock` and run `pixi lock` if you change tool dependencies.

## Optional toolchains

- Set `VCPKG_ROOT` to use an existing vcpkg installation whose ports support the project's `builtin-baseline`. If that checkout lacks a required port version, unset `VCPKG_ROOT` and rerun configure to use the project-managed `.tools/vcpkg`.
- On Windows, try `pixi run -e xclang test` for a native xclang build.
- Use `pixi run test-dll` or `pixi run -e xclang test-dll` to exercise the Windows shared-library presets.
- Use `pixi run build-linux` on Windows to cross-compile for Linux. `pixi run test-linux` builds on Windows and runs the tests in WSL Ubuntu. The `xclang-linux` Pixi environment sets `LD_LIBRARY_PATH` to the C++ runtime and vcpkg Debug library directories. Set `CPPKITS_WSL_DISTRO` to select another distribution.

Once vcpkg is available, you can run CMake directly. Enter `pixi shell -e xclang`
or `pixi shell -e xclang-linux`, then run `cmake --preset xclang` or
`cmake --preset xclang-linux`, respectively. The first Linux configure builds
the shared C++ runtime. Subsequent builds reuse it.
