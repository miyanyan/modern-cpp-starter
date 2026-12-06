# modern-cpp-starter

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
在 GitHub 上点击 [Use this template](https://github.com/miyanyan/modern-cpp-starter/generate) 创建自己的仓库。
克隆新仓库，在项目根目录打开终端。三个平台都用同一条命令构建并运行示例：

```sh
pixi run --locked start
```

首次运行会准备构建工具并安装 fmt。看到 `Hello, modern C++!` 后，打开
`src/main.cpp`，修改问候语并保存，再运行一次同样的命令即可看到新输出。

已有可用的 vcpkg 时，把 `VCPKG_ROOT` 指向它的安装根目录。例如在 PowerShell 中执行
`$env:VCPKG_ROOT = 'D:\dev\vcpkg'`，然后运行上面的命令。目录中须包含
`vcpkg.exe`（Linux 和 macOS 为 `vcpkg`）以及 `scripts/buildsystems/vcpkg.cmake`。
模板直接使用这份安装，由你维护其版本。路径无效时，构建会报出缺少的文件。
未设置 `VCPKG_ROOT` 时，pixi 构建任务会在项目的 `.tools/vcpkg` 自动准备固定版本。
切换安装后，运行 `pixi run configure` 会自动刷新构建缓存。直接使用 CMake 时可运行
`cmake --fresh --preset <preset>`。

开始开发时，在项目根目录初始化一次，再进入开发环境：

```powershell
pixi run --locked setup
pixi shell
```

pixi 从 `https://prefix.dev/miyanyan/miyanyan` 安装 clice 1.0.0，并在多个项目间复用包缓存。
setup 生成编译数据库，并在已有 Git 仓库中安装提交钩子。
进入 shell 后可以直接使用 clice：

```sh
clice --version
clice format src/main.cpp --check
clice lint
```

把 `--check` 去掉即可格式化文件。`clice lint` 自动读取当前 pixi 环境对应的编译数据库。
以后打开新终端，只需在项目中运行 `pixi shell`，用完输入 `exit` 退出。
只执行一条命令时也可以用 `pixi run clice lint`。

[GitHub Actions 工作流](.github/workflows/ci.yml) 在每次 push 和 pull request 时，
对 Windows x64、Ubuntu x64、macOS Apple Silicon 分别执行同一组 `setup`、`start`、
`test` 和 `check` 命令。各平台结果可在仓库的 Actions 页查看。Linux ARM64 和
macOS Intel 有锁定环境，尚待验证。

| 命令 | 用途 |
| --- | --- |
| `pixi run build` | 构建项目 |
| `pixi run test` | 构建并运行基础 CTest |
| `pixi run check` | 格式检查和静态分析 |
| `pixi run fmt` | 格式化 src、include、tests 中的 C++ 源文件和头文件 |
| `pixi run doctor` | 检测工具和编译器 |
| `pixi run package-template` | 生成 dist/modern-cpp-starter-template.zip |

提交钩子只格式化上述目录中本次提交的 C++ 文件。fmt 和 check 也覆盖尚未加入 CMake 目标的头文件。

check 组合格式检查与 lint。格式化直接处理源文件，lint 先配置 CMake 以获得当前平台的编译数据库。
提交钩子按具体文件格式化，使用不依赖编译数据库的 format 配置。
若修改了 CMake 目标，运行 `pixi run configure` 刷新编译数据库，再运行 `clice lint`。
可用 `pixi run --locked clice --version` 查看当前环境中的版本。

## 修改为自己的项目

根目录配置归项目所有，模板实现集中放在 `.cppkits/`：

```text
.cppkits/
  presets.json           隐藏的 cppkits-* 基础 presets
  cmake/                 工具链、triplet 和运行时部署函数
  tools/                 安装、环境准备、打包脚本和工具版本
CMakeLists.txt           项目目标、依赖和测试
CMakePresets.json        include 基础配置，定义项目公开 presets
CMakeUserPresets.json    个人配置（Git 忽略，不打包）
pixi.toml                项目环境和公共任务，可自由扩展
vcpkg.json              项目 C++ 依赖
clice.toml              项目检查配置
```

根目录 `CMakePresets.json` 通过 `include` 引用 `.cppkits/presets.json`，
可以在公开 preset 中增加 cacheVariables 或创建新 preset 继承现有配置。
个人机器路径放在 `CMakeUserPresets.json`；该文件自动继承项目 presets 的可见范围。
同名 preset 不能重复定义，扩展时请使用新名字。

pixi 没有通用 manifest include，所以 `pixi.toml` 留在根目录由项目维护。
内部辅助任务以 `_cppkits-` 开头；用户可增加 docs、bench 等任务，或修改公共任务的依赖。
升级模板时更新 `.cppkits/` 并审阅所需的根配置迁移，不自动覆盖用户文件。

现有任务通过 CPPKITS_PROFILE 选择 preset，并使用 `build/<preset>` 作为构建目录。
新增配置时同步设置 pixi feature/environment 的 CPPKITS_PROFILE 和 clice 的编译数据库规则；
若使用不同的构建目录布局，可直接在 pixi 公共任务中调用自己的 CMake 命令。

- 修改 pixi.toml、vcpkg.json 的 name 和 CMakeLists.txt 的 project 名称。
- 替换 src/main.cpp。给 hello 目标改名时，同步更新 CMakeLists.txt 中的测试和 start 目标引用。
- C++ 依赖添加到 vcpkg.json，再在 CMake 中使用 find_package/target_link_libraries。
- Python 依赖使用 `pixi add --pypi 包名`。修改环境后更新并提交 pixi.lock。
- clice 版本和来源由 pixi.toml 指定。升级时更新并提交 pixi.lock。
- `.cppkits/tools/versions.json` 固定自动安装的 vcpkg 版本。升级时同步更新 `vcpkg.json` 的 `builtin-baseline`。
  外部 vcpkg 的 ports 版本库也须包含该 baseline 要求的版本，否则在解析依赖时会报错。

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
hello 输出，可通过 CPPKITS_WSL_DISTRO 指定发行版；改名或修改输出时需调整 .cppkits/tools/dev.py。

这些任务和 xclang 环境目前仅在 Windows 下提供。Linux/macOS 原生开发直接使用默认环境，
采用本机 C++ 编译器，不需要 WSL 或上述交叉编译运行时；可通过 CC/CXX 选择编译器。

各配置使用独立 build 子目录。首次配置不要并发运行，共享的 vcpkg 工作目录会被修改。
不同操作系统请使用独立 checkout/解压目录，避免复用 vcpkg、CMake 和 pixi 缓存。
当前配置为 Debug；macOS、ARM64 和 import std 尚未实机验证。
Windows x64/MSVC 和 WSL Ubuntu x64/GCC 13 的 setup、test、check 已实际通过。

## 网络与本地文件

可在终端设置 HTTP_PROXY / HTTPS_PROXY。pixi 按锁文件下载并校验工具包。
vcpkg 的下载缓存和镜像可通过 X_VCPKG_ASSET_SOURCES 配置。

.pixi、.tools、build、dist 均不纳入 Git，也不会包含在模板 ZIP 中。
