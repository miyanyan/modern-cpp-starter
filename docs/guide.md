# miyan-cppkits

Windows x64 上验证过的 modern C++ 项目模板：pixi 管理工具和 Python，
vcpkg 管理 C++ 依赖，CMake/Ninja 构建，clice 检查，pre-commit 执行提交钩子。
当前是可运行的最小验证版，尚未承诺所有平台或所有 vcpkg ports 兼容。

## 开始使用

先安装 [pixi](https://pixi.sh)。默认 MSVC 环境还需要 Visual Studio / Build Tools
的 Desktop development with C++ 工作负载与 Windows SDK。

在项目目录运行：

```powershell
pixi run --locked setup
pixi run --locked test
pixi run --locked check
```

setup 会准备固定 commit 的 vcpkg、下载并校验 clice、检测 MSVC、
配置 CMake、安装 Git hook。未初始化 Git 时会跳过 hook，之后重新 setup 即可。
无需全局安装 Python、CMake、Ninja、Git 或 pre-commit；它们由 pixi 安装。
新项目可以自行初始化 Git，工具不会自动提交代码。

## 可选 xclang

```powershell
pixi run --locked -e xclang setup
pixi run --locked -e xclang test
pixi run --locked -e xclang check
```

pixi 只在选择 xclang 环境时安装 xclang。当前目标为 Windows x64 MinGW/libc++，
并通过 overlay triplet 同时用于主项目和 vcpkg 依赖。host triplet 也采用 xclang，
避免默认 host 工具链隐式选择 MSVC。本机验证成功，但尚未在无 VS 的干净机器上验证。
这不是 MSVC ABI profile，不能直接混入 MSVC C++ 二进制库。

两个 profile 的产物分别位于 build/msvc 和 build/xclang，不共用 CMake cache。
不要同时启动两个首次配置：它们共享 .tools/vcpkg 的工作目录。

## DLL 与 Windows → Linux 交叉编译

原有 test 任务保留静态库配置，以下任务专门验证共享库（不是 header-only）：

```powershell
# Windows DLL，分别使用 MSVC 和 xclang/MinGW
pixi run --locked test-dll
pixi run --locked -e xclang test-dll
pixi run --locked python tests/integration/verify_dll.py

# 在 Windows 上生成 Linux x64 ELF + fmt .so
pixi run --locked -e xclang build-linux
# 编译后在已有 WSL Ubuntu 中运行；不会在 WSL 中重新编译
pixi run --locked -e xclang test-linux
pixi run --locked python tests/integration/verify_linux.py

# 对各自的编译数据库运行检查
pixi run --locked check-dll
pixi run --locked -e xclang check-dll
pixi run --locked -e xclang check-linux
```

test-linux 默认使用已有的 WSL Ubuntu，可用 CPPKITS_WSL_DISTRO 指定其他发行版。
没有 WSL 时可以执行 build-linux，把 hello、libfmtd.so.12 和相邻的
libc++.so.1、libc++abi.so.1、libunwind.so.1 一起复制到 Linux x64 运行。
当前 test-linux 是验证示例输出的 WSL smoke test，不是完整的跨平台 CTest runner。

新增配置隔离在 build/msvc-dll、build/xclang-dll、build/xclang-linux。
Windows 版显式复制 fmt DLL 到程序目录；Linux 版按 SONAME 复制 fmt .so，使用 $ORIGIN
查找相邻共享库。CMake 配置会拒绝把静态 fmt 当作共享库完成验证。
verify 脚本还检查二进制导入表，并验证缺库失败、补齐后运行成功；需要先完成对应构建，
且依赖已安装的 xclang 二进制检查工具。隔离测试目录保留在被 Git 忽略的 .tools 中。

xclang 的 host triplet 始终是 Windows，Linux target triplet 单独配置。
包装 toolchain 将目标传入每个 port，并将 vcpkg 的 MinGW 标记转换为 CMake 的 Windows
平台名称；否则动态库可能被错误导出成 .so 路径，缺少 IMPORTED_IMPLIB。
本例的 MSVC 构建为 Debug，依赖本机 Debug CRT；它不等于可向用户发布的 Release 包。

## 日常命令

| 命令 | 行为 |
| --- | --- |
| pixi run build | 配置并增量构建 |
| pixi run test | 构建并运行 CTest |
| pixi run check | 全量 C++ 格式检查 + clice lint，不改源码 |
| pixi run fmt | 格式化项目源文件 |
| pixi run lint | 对当前编译数据库执行 clang-tidy 检查 |
| pixi run doctor | 显示实际工具路径并检测所选编译器 |
| pixi run pre-commit run --all-files | 检查 Git 跟踪的全部匹配文件 |

上述命令均可加 --locked（禁止隐式更新锁文件）及 -e xclang。
提交钩子只格式化传入的 C++ 文件；修改文件后 pre-commit 会要求用户检查并重新暂存。
完整 lint 放在手动 check / CI 中，不阻塞每次提交进行全项目配置。

clice.toml 提供 msvc/xclang 及 DLL、Linux 配置，默认编辑器配置为 msvc；
编辑器请选择 .tools/clice/clice/bin/clice.exe，并切换到对应的 configuration。
未安装或验证任何编辑器插件。

## 文件与版本

- pixi.toml / pixi.lock：工具和 Python 环境（Python 依赖也可添加于这里）。
- vcpkg.json：C++ 依赖和 builtin-baseline。示例使用真正编译链接的 fmt。
- tools/versions.json：vcpkg commit、clice 发行包和 SHA256。
- CMakePresets.json：编译配置；MSVC 使用静态 CRT，与 vcpkg triplet 一致。
- cmake/triplets：xclang 与 vcpkg 的工具链集成。
- tools/dev.py：跨工具的少量初始化逻辑。
- .clang-format / .clang-tidy：C++ 检查策略。

添加 C++ 库时修改 vcpkg.json，并在 CMake 中使用 find_package/target_link_libraries。
添加 Python 依赖可用 pixi add --pypi 包名，然后提交更新后的 manifest 与 lock。
vcpkg 工具 commit 与 builtin-baseline 在此模板中保持一致，升级时同时更新。
当前 clone 是固定 commit 的浅克隆；引入历史 overrides/自定义 registry 时，
需要补齐相应版本 Git 对象，不能假定已缓存整个历史。

## 网络与缓存

默认使用官方来源，遵守本机的代理设置。下载 clice 的 curl 需要显式 HTTP(S)_PROXY
时，由用户在当前终端设置；本模板不修改系统代理或系统 PATH。

可为 clice 发行包选择支持“前缀 + 完整 GitHub URL”的镜像：

```powershell
$env:CPPKITS_GITHUB_PREFIX = "https://你选择的代理域名/"
pixi run setup
```

这个设置仅影响 clice，不能视为全链路镜像。
vcpkg ports 可另外设置 X_VCPKG_ASSET_SOURCES；pixi channel、vcpkg Git 仓库、
bootstrap 和 MSYS2 工具下载需分别处理。没有硬编码公共代理，也不会跳过 SHA 校验。

工具存放于 .pixi / .tools，构建产物位于 build，均不纳入 Git。
vcpkg 默认二进制缓存可复用；当前未配置团队远程缓存。

## 验证边界

详见 [验证记录](validation.md)。此模板验证的是一个 C++20 + fmt 的端到端例子。
已验证 Windows → Linux x64 的共享 fmt 示例。尚未覆盖 modules/import std、代码生成、
Python 扩展、其他交叉编译目标、Linux/macOS 原生开发环境、
Python/文档格式检查、模板迁移和远程 CI。生成头文件项目需在 lint 前增加生成步骤。

