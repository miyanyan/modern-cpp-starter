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

Use `pixi run init` without an argument to use the checkout directory name.
The test task builds the project with CMake and runs the tests registered with CTest.
To run the sample yourself after building, use `build/msvc/bin/my-app.exe` on Windows
or `./build/native/bin/my-app` on Linux and macOS.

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
| Targets, sources, or C++ standard | Edit [CMakeLists.txt](CMakeLists.txt) using `add_executable()`, `add_library()`, and `target_compile_features()`. |
| C++ dependencies | Add the port to [vcpkg.json](vcpkg.json) and link its imported target with `target_link_libraries()`. |
| Tests | Register them with `add_test()` or add a test directory with `add_subdirectory(tests)`. |
| Project name, development tools, or commands | Use `pixi run init` for the name. Edit dependencies and tasks in [pixi.toml](pixi.toml). |

Keep sources in `src/`, headers in `include/`, and tests in `tests/` to include
them in formatting and template archives. The built-in presets and toolchains
live in [`.cppkits/`](.cppkits/). Add project-specific presets to
the root `CMakePresets.json`. Native and WSL builds both run tests registered with CMake.

- Set `VCPKG_ROOT` to use an existing vcpkg installation whose ports support the project's `builtin-baseline`. When unset, the build installs the pinned version in `.tools/vcpkg`.
- On Windows, try `pixi run -e xclang test` for a native xclang build.
- Use `pixi run build-linux` on Windows to cross-compile for Linux. `pixi run test-linux` builds on Windows and runs the tests in WSL Ubuntu. The `xclang-linux` Pixi environment sets `LD_LIBRARY_PATH` to the C++ runtime and vcpkg Debug library directories. Set `CPPKITS_WSL_DISTRO` to select another distribution.

Once vcpkg is available, you can run CMake directly. Enter `pixi shell -e xclang`
or `pixi shell -e xclang-linux`, then run `cmake --preset xclang` or
`cmake --preset xclang-linux`, respectively. The first Linux configure builds
the shared C++ runtime. Subsequent builds reuse it.
