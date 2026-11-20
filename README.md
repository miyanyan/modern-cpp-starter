# miyan-cppkits

C++20 跨平台项目模板：pixi 管理工具和 Python，vcpkg 管理 C++ 依赖，
CMake/Ninja 构建，clice + pre-commit 检查代码。示例链接 fmt 编译库。

## 开始使用

安装 [pixi](https://pixi.sh)，并准备系统编译器和 SDK：

| 平台 | 系统依赖 | 原生配置 |
| --- | --- | --- |
| Windows x64 | VS / Build Tools 的 Desktop development with C++ 和 Windows SDK | msvc |
| Linux x64 / ARM64（glibc） | GCC/Clang、开发头文件、curl、zip、unzip、tar、pkg-config | native |
| macOS Intel / Apple Silicon | Xcode Command Line Tools（`xcode-select --install`） | native |

Ubuntu 可用 `sudo apt install build-essential curl zip unzip tar pkg-config` 准备依赖。
三个平台使用相同命令：

```powershell
pixi run --locked setup
pixi run --locked test
pixi run --locked check
```

pixi 安装 Python、CMake、Ninja、Git 和 pre-commit；setup 准备固定版本的 vcpkg、
clice 和 C++ 依赖，并在已有 Git 仓库中安装提交钩子。

| 命令 | 用途 |
| --- | --- |
| `pixi run build` | 构建项目 |
| `pixi run test` | 构建并运行基础 CTest |
| `pixi run check` | 格式检查和静态分析 |
| `pixi run fmt` | 格式化 src |
| `pixi run doctor` | 检测工具和编译器 |
| `pixi run package-template` | 生成 dist/miyan-cppkits-template.zip |

提交钩子格式化本次提交的 C++ 文件；完整检查使用 check。

fmt、lint 和提交钩子直接调用 clice CLI，check 由 pixi 组合格式检查与 lint。
按目录格式化与 lint 均先配置 CMake，以获得当前平台的编译数据库；不会先编译。
提交钩子按具体文件格式化，使用不依赖编译数据库的 format 配置。也可以直接使用 CLI：

```powershell
pixi run clice --help
pixi run clice format src/main.cpp --workspace . --configuration format --check
pixi run lint
```

直接调用 clice lint 时，先运行 configure，并指定 Windows 的 msvc 或 Linux/macOS 的 native
configuration。Python 只处理工具安装、MSVC 环境和可选交叉编译准备，不转发 clice 参数。
clice 发行包按平台/架构选择，校验 SHA256；Unix 使用 tar.gz，Windows 使用 zip。

## 修改为自己的项目

- 修改 pixi.toml、vcpkg.json 的 name 和 CMakeLists.txt 的 project 名称。
- 替换 src/main.cpp，并调整 CMake 的 hello 目标和基础测试。
- C++ 依赖添加到 vcpkg.json，再在 CMake 中使用 find_package/target_link_libraries。
- Python 依赖使用 `pixi add --pypi 包名`。修改环境后更新并提交 pixi.lock。
- tools/versions.json 固定 vcpkg 和 clice 版本；升级 vcpkg 时同步更新 builtin-baseline。

## Windows 可选编译配置

Windows 默认使用 MSVC 和静态 fmt。DLL 配置使用 `pixi run test-dll`，
所有配置统一使用 `check`，通过 pixi 环境选择编译配置：

```sh
pixi run check                        # 当前平台默认配置
pixi run -e xclang check              # Windows xclang 静态库
pixi run -e xclang-linux check        # Windows → Linux
```

同一个环境下，configure、build、test、fmt、lint、check 使用相同配置。

```powershell
# 实验配置：xclang 的 Windows MinGW ABI，依赖也使用相同工具链
pixi run --locked -e xclang test
pixi run --locked -e xclang test-dll

# 实验配置：Windows → Linux x64/glibc
pixi run --locked -e xclang build-linux
pixi run --locked -e xclang test-linux
```

xclang 按需安装；MinGW 依赖不能混用 MSVC C++ 二进制库，第三方 DLL 兼容性需单独验证。
Windows → Linux 交叉编译首次构建会从 xclang 随附源码构建共享 libc++、libc++abi、libunwind，
部署时需携带程序目录中的运行时与 fmt .so。test-linux 在已有 WSL Ubuntu 中检查
hello 输出，可通过 CPPKITS_WSL_DISTRO 指定发行版；改名或修改输出时需调整 tools/dev.py。

这些任务和 xclang 环境目前仅在 Windows 下提供。Linux/macOS 原生开发直接使用默认环境，
采用本机 C++ 编译器，不需要 WSL 或上述交叉编译运行时；可通过 CC/CXX 选择编译器。

各配置使用独立 build 子目录。首次配置不要并发运行，共享的 vcpkg 工作目录会被修改。
不同操作系统请使用独立 checkout/解压目录，避免复用 vcpkg、CMake 和 pixi 缓存。
当前配置为 Debug；macOS、ARM64 和 import std 尚未实机验证。
Windows x64/MSVC 和 WSL Ubuntu x64/GCC 13 的 setup、test、check 已实际通过。

## 网络与本地文件

默认使用官方来源，可在终端设置 HTTP_PROXY / HTTPS_PROXY。
CPPKITS_GITHUB_PREFIX 仅为 clice 下载 URL 添加镜像前缀；
vcpkg 下载缓存/镜像需另行配置 X_VCPKG_ASSET_SOURCES，pixi channel 也单独配置。
不承诺国内无代理首次安装，下载仍执行 SHA256 校验。

.pixi、.tools、build、dist 均不纳入 Git，也不会包含在模板 ZIP 中。
