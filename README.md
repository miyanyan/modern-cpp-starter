# miyan-cppkits

一个小型 C++20 项目模板：**pixi + vcpkg + CMake/Ninja + clice + pre-commit**。
已在 Windows x64 验证 MSVC、xclang，以及 Windows → Linux x64 交叉编译。

## 三步开始

准备 Windows x64 和 [pixi](https://pixi.sh)。默认编译器需要 Visual Studio / Build Tools
的 **Desktop development with C++** 工作负载与 Windows SDK。
解压模板到自己的项目目录，在 PowerShell 中运行：

```powershell
pixi run --locked setup
pixi run --locked test
pixi run --locked check
```

pixi 安装 Python、CMake、Ninja、Git、pre-commit；setup 准备固定版本的 vcpkg 和 clice，
安装 fmt 依赖并配置项目。有 Git 仓库时自动安装提交钩子，没有则跳过。
需要初始化 Git 时运行 `pixi run git init -b main`，然后重新运行 setup。

## 日常使用

| 命令 | 用途 |
| --- | --- |
| `pixi run build` | 增量构建 |
| `pixi run test` | 构建并运行 CTest |
| `pixi run check` | C++ 格式检查和 lint，不修改源码 |
| `pixi run fmt` | 格式化源码 |
| `pixi run doctor` | 检测工具路径和编译器 |

提交时只格式化传入的 C++ 文件，完整语义检查使用 check。
在 CI 或严格复现环境中加上 `--locked`，禁止隐式修改 pixi.lock。

## 换编译器与共享库

```powershell
# xclang 是可选环境，首次使用才安装
pixi run --locked -e xclang test

# 默认 test 使用 fmt 静态库；以下使用真正的 DLL
pixi run --locked test-dll
pixi run --locked -e xclang test-dll

# Windows 上交叉编译 Linux x64 程序与 fmt .so
pixi run --locked -e xclang build-linux
# 在已有 WSL Ubuntu 中执行产物
pixi run --locked -e xclang test-linux
```

Linux 运行测试要求已有 WSL，其他发行版可通过 CPPKITS_WSL_DISTRO 指定。
各配置使用独立 build 子目录；不要并发首次配置，它们共享 vcpkg 工作目录。

## 改成你的项目

1. 修改 pixi.toml、vcpkg.json 的 name，以及 CMakeLists.txt 的 project 名称。
   修改 pixi.toml 后运行 `pixi install` 更新锁文件。
2. 替换 src/main.cpp；当前示例目标名是 hello，想改名时同步更新 CMake 测试与 Linux smoke test。
3. C++ 依赖添加到 vcpkg.json，再在 CMake 中 find_package / target_link_libraries。
4. Python 依赖用 `pixi add --pypi 包名`，提交 manifest 和 pixi.lock。
5. 保留 tools、cmake 和检查配置；tests/integration 是模板验证脚本，可按项目需要保留。

```text
src/                     示例源码
CMakeLists.txt           构建与示例测试
CMakePresets.json         编译配置
pixi.toml / pixi.lock     工具和 Python 环境
vcpkg.json               C++ 依赖
cmake/                   xclang toolchain 与 triplet
tools/                   初始化、诊断和模板打包
clice.toml               各配置的编译数据库
.pre-commit-config.yaml  提交检查
```

## 分发模板

```powershell
pixi run package-template
```

生成 dist/miyan-cppkits-template.zip，仅包含源码、配置、锁文件和文档，
不包含 .git、.pixi、.tools、build 或本机缓存。解压后按“三步开始”使用。

[详细配置与网络说明](docs/guide.md) · [实测记录和支持范围](docs/validation.md)

[真实库验证：spdlog](examples/spdlog/README.md)：MSVC DLL 全套测试通过；
xclang Linux 在统一共享 C++ 运行时后全套测试通过；Windows xclang 应用 [MDC 兼容补丁](docs/windows-mdc.md) 后全套测试通过。
Windows xclang 也可通过 `--msvc-abi` 使用 MSVC ABI/STL，在不修改 spdlog 源码的情况下通过完整测试，配置见同一文档。
Linux 首次配置会额外构建运行时，详见 [共享运行时修复与部署](docs/linux-shared-runtime.md)。

当前模板面向 Windows x64。Linux/macOS 原生开发、ARM64、modules/import std 尚未验证。
网络默认使用官方来源；本机验证使用过现有代理，不承诺国内无代理首次安装。
