# 本地验证记录

日期：2026-11-18（Asia/Shanghai）。
环境：Windows x64，已有 pixi 0.76.2、Visual Studio 18 Community。
目标目录开始为空；本次未修改旁边的 vcpkg 仓库。

## 已通过

| 项目 | 结果 |
| --- | --- |
| pixi 默认环境安装 | Python 3.13.18、CMake 4.5.0、Ninja、Git、pre-commit 4.7.0 |
| pixi xclang 可选环境 | xclang 23.1.5.2，实际 Clang 23.1.5 |
| vcpkg 固定 commit 获取与 bootstrap | de36db04550a8625e3154b1a758c60035901f244；工具版本 2026-10-29 |
| clice 发行包 | 1.0.0，下载后 SHA256 与固定清单一致 |
| MSVC 构建 | fmt 12.2.1 静态库与 hello.exe 链接成功 |
| xclang 构建 | fmt 12.2.1 按 xclang triplet 重新编译并链接成功 |
| CTest | 两种 profile 各 1/1 通过 |
| clice format --check | 两种 profile 的源码格式通过 |
| clice lint | 两种 profile 各检查 1 个 translation unit，0 findings |
| pre-commit | 安装 Git hook 并对 src/main.cpp 实际执行通过 |
| 负向检查 | 格式错误返回非零；hook 修复被跟踪文件并返回失败；编译错误令 lint 返回非零 |
| 重复 setup | 已验证可重复执行 |

负向测试临时改动了示例源文件，最终已恢复。为测试 pre-commit 的文件修改检测，
曾临时暂存 src/main.cpp，测试后已撤销暂存；未创建提交。

## 实测问题及处理

- GitHub release 直连和 ghproxy.net 本次均遇到 TLS 错误。
  使用本机已有的 127.0.0.1:7890 HTTP 代理后下载成功。
  vcpkg bootstrap 也读取了已有系统代理。这不是免 VPN/免代理验证。
- MSVC 默认 /MDd 与 x64-windows-static 的 /MTd 不匹配。
  已在 preset 统一 CMAKE_MSVC_RUNTIME_LIBRARY。
- xclang target 与默认 MSVC host 原本不同。
  最终显式设置 xclang host triplet，避免该 profile 隐式要求 MSVC。
- clice 必须绑定正确的编译数据库，已分别声明 msvc / xclang configuration。
- pre-commit 通过 Git diff 检测格式化修改；只用未跟踪文件做负向测试不能验证这一点，
  因此实际对临时暂存的文件重新进行了测试。

## 不代表已验证

没有在干净虚拟机上验证“只安装 pixi 即可”；没有验证 Linux/macOS 原生开发环境、所有 ports、
modules/import std、SDK 自动分发和离线/国内无代理使用。

## 追加验证：DLL 和 Windows → Linux x64

原始验证使用 fmt 静态库，未使用 fmt::fmt-header-only。本轮保留静态配置，新增共享配置。

| 配置 | 编译器与产物 | 结果 |
| --- | --- | --- |
| msvc-dll | MSVC → hello.exe + fmtd.dll | CTest 1/1；PE 导入表包含 fmtd.dll |
| xclang-dll | Windows xclang → hello.exe + libfmtd.dll | CTest 1/1；PE 导入表包含 libfmtd.dll |
| xclang-linux | Windows xclang → Linux x64 hello + libfmtd.so.12 | WSL Ubuntu 运行输出 Hello, modern C++! |

两个 Windows 配置均在隔离目录验证：只放 exe 时返回 0xC0000135 (DLL_NOT_FOUND)，
复制 DLL 后退出码为 0，输出正确。PATH 限制到 Windows System32。
Linux 产物经 llvm-readelf 确认为 ELF64/X86-64，NEEDED 为 libfmtd.so.12，RUNPATH 为 $ORIGIN；
在隔离目录、不使用 LD_LIBRARY_PATH/LD_PRELOAD 时，缺 .so 会失败，补 .so 后成功。
所有编译均由 Windows clang++.exe 完成，WSL 仅用于执行产物。
三个新增配置的 clice format / lint 也分别通过，均为 1 个 translation unit、0 findings。

动态测试发现的问题：原 triplet 的 VCPKG_CMAKE_SYSTEM_NAME=MinGW 传给 CMake 后，
原生 xclang toolchain 没有覆盖它，导致动态库导出为 libfmtd.so 且没有 IMPORTED_IMPLIB。
已新增包装 toolchain 显式设置 CMAKE_SYSTEM_NAME=Windows；Linux 包装则显式选择 Linux target。
目标选项放入 chainload 文件，确保不仅主项目、每个 vcpkg port 也收到正确目标。

当前只验证 Windows x64 → Linux x64/glibc，不代表 ARM64、musl、macOS 或所有 ports 已通过。
编译数据库中 CMake 自动发现的 std module 源路径仍指向工具链宿主目录；本例不使用 import std，
模块路径选择仍需在后续模块专项验证中处理，不能据此声称模块交叉编译已支持。

## 模板打包与独立解压验证

模板源码、配置、锁文件和文档已单独打包；排除 .git、.pixi、.tools、build、dist 和 Python 缓存。
将归档解压到 dist/smoke 后，从没有项目内工具环境和构建目录的状态执行了 setup、test、check：
MSVC 编译和 CTest 1/1 通过，clice 检查 1 个 translation unit、0 findings。
解压目录没有自己的 Git 仓库，setup 正确跳过 hook 安装。

此次复用了机器级 pixi 包缓存、vcpkg 二进制缓存、现有 MSVC/SDK 和系统代理，
验证的是模板可复制且没有硬编码原目录，不是完全离线或全新操作系统安装测试。
移动到 tests/integration 的 DLL 与 Linux 动态加载验证脚本也已重新执行通过。

## 2026-11-19：真实库补充验证

新增 [spdlog 1.17.0 完整验证记录](../examples/spdlog/README.md)。
MSVC DLL 的上游测试全部通过（184 用例、669 断言）；xclang Windows 的 MDC 测试失败，
Linux 交叉共享库出现异常处理/退出阶段失败。此前 hello/fmt 样例通过不能外推为真实库全面兼容。

后续修复：统一共享 C++ 运行时后，Linux 完整上游测试 179 用例、588 断言通过，进程退出 0。
最小跨 DSO 异常回归及 fmt 示例亦通过，见 [修复记录](linux-shared-runtime.md)。
Windows xclang 应用本地 MDC 补丁后，183 用例、647 断言全部通过；
最小跨 DLL TLS 测试也通过，见 [Windows MDC 修复](windows-mdc.md)。
另验证 xclang clang-cl + MSVC ABI/STL 路线：原始 spdlog 无源码补丁，
184 用例、648 断言通过；fmt/Catch2 使用 MSVC 构建的 x64-windows 包。
