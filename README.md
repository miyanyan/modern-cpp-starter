# miyan-cppkits

Windows x64 的 C++20 项目模板：pixi 管理工具和 Python，vcpkg 管理 C++ 依赖，
CMake/Ninja 构建，clice + pre-commit 检查代码。示例链接 fmt 编译库。

## 开始使用

安装 [pixi](https://pixi.sh) 和 Visual Studio / Build Tools 的
**Desktop development with C++** 工作负载及 Windows SDK，然后运行：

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

## 修改为自己的项目

- 修改 pixi.toml、vcpkg.json 的 name 和 CMakeLists.txt 的 project 名称。
- 替换 src/main.cpp，并调整 CMake 的 hello 目标和基础测试。
- C++ 依赖添加到 vcpkg.json，再在 CMake 中使用 find_package/target_link_libraries。
- Python 依赖使用 `pixi add --pypi 包名`。修改环境后更新并提交 pixi.lock。
- tools/versions.json 固定 vcpkg 和 clice 版本；升级 vcpkg 时同步更新 builtin-baseline。

## 可选编译配置

默认使用 MSVC 和静态 fmt。DLL 配置使用 `pixi run test-dll`，
对应检查使用 `pixi run check-dll`。

```powershell
# 实验配置：xclang 的 Windows MinGW ABI，依赖也使用相同工具链
pixi run --locked -e xclang test
pixi run --locked -e xclang test-dll

# 实验配置：Windows → Linux x64/glibc
pixi run --locked -e xclang build-linux
pixi run --locked -e xclang test-linux
```

xclang 按需安装；MinGW 依赖不能混用 MSVC C++ 二进制库，第三方 DLL 兼容性需单独验证。
Linux 首次构建会从 xclang 随附源码构建共享 libc++、libc++abi、libunwind，
部署时需携带程序目录中的运行时与 fmt .so。test-linux 在已有 WSL Ubuntu 中检查
hello 输出，可通过 CPPKITS_WSL_DISTRO 指定发行版；改名或修改输出时需调整 tools/dev.py。

各配置使用独立 build 子目录。首次配置不要并发运行，共享的 vcpkg 工作目录会被修改。
当前配置为 Debug；Linux/macOS 原生开发、ARM64 和 import std 尚未验证。

## 网络与本地文件

默认使用官方来源，可在终端设置 HTTP_PROXY / HTTPS_PROXY。
CPPKITS_GITHUB_PREFIX 仅为 clice 下载 URL 添加镜像前缀；
vcpkg 下载缓存/镜像需另行配置 X_VCPKG_ASSET_SOURCES，pixi channel 也单独配置。
不承诺国内无代理首次安装，下载仍执行 SHA256 校验。

.pixi、.tools、build、dist 均不纳入 Git，也不会包含在模板 ZIP 中。
