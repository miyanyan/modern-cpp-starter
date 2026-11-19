# xclang Linux 共享库运行时修复

2026-11-19，本模板的 Windows → Linux x64/glibc 配置已修复 spdlog 运行测试失败。

## 原因与证据

xclang 23.1.5.2 的默认 Linux cfg 带有 -static-libstdc++ / -static-libgcc，
把 libc++、libc++abi、libunwind 静态链接进各个 ELF 文件。
旧 spdlog .so 的符号表中，__cxa_rethrow 是 LOCAL HIDDEN；不同 DSO 的异常状态不能统一。
不是“所有静态运行时都不能放进 .so”，而是此工具链的默认隐藏运行时与跨 DSO C++ 接口不兼容。

不依赖 spdlog 的最小复现位于 examples/runtime-boundary：
工作线程上由 EXE 调用 .so，分别验证 EXE 抛出 → .so 捕获重抛 → EXE 捕获，
以及 .so 抛出 → EXE 捕获，共 100 次。
原运行时配置退出 134，报告未捕获 std::runtime_error；统一共享运行时后退出 0。

旧 spdlog 全量测试在 async_error_handler2 中 SIGABRT；即使排除它，退出时仍有堆损坏。
换运行时并重建全部依赖后，未经修改的上游完整测试 179 用例、588 断言通过，进程退出 0。
这组对照支持运行时边界是本次问题的关键原因，不依赖关闭异常或跳过测试。

## 修复方式

1. tools/linux_runtime.py 使用锁定的 xclang 包自带 LLVM 源码，构建共享 libc++/libc++abi/libunwind。
   不修改 pixi 安装目录，也不下载另外一版 libc++。
2. Linux 包装 toolchain 统一使用新运行时头文件，使用 -nostdlib++ 和 --unwindlib=none
   禁用驱动自动加入的静态 C++ 运行时，显式链接共享 libc++、libc++abi、libunwind。
3. 同一 toolchain 应用于 EXE、spdlog、vcpkg 的 fmt 和 Catch2；不能只给主程序加参数。
4. 运行时构建标识加入 vcpkg 的环境追踪，避免复用旧 ABI 的依赖。
   主项目在运行时标识变化时刷新 CMake cache，避免旧 *_FLAGS 缓存继续生效。
5. 部署共享运行时到产物目录，用 $ORIGIN 查找。运行时自己也设置 $ORIGIN。

首次 Linux configure 会额外构建运行时；后续按构建脚本与编译器版本生成的标识复用。
生成目录为 .tools/linux-runtime，日志为 build/runtime-linux/shared-runtime.log。

## 使用与验证

```powershell
pixi run --locked -e xclang test-linux
pixi run --locked -e xclang python tools/validate_spdlog.py xclang-linux
pixi run --locked -e xclang python tests/integration/verify_runtime_boundary.py
pixi run --locked python tests/integration/verify_linux.py
```

已通过：原 fmt 示例、fmt 缺库负向测试、跨 DSO 异常最小回归、spdlog 完整上游测试。
ELF NEEDED 确认 fmt 与 spdlog 都使用 libc++.so.1、libc++abi.so.1、libunwind.so.1。
原失败日志保留于 build/spdlog/xclang-linux/before-shared-runtime.log，
修复后的日志位于同目录 validation.log。

## 部署与范围

原来的 hello + libfmtd.so.12 还需附带：libc++.so.1、libc++abi.so.1、libunwind.so.1。
模板自动复制这些运行时；实际分发运行时二进制时应一并遵守 LLVM 的许可。
现在这一 profile 不再满足“除了 OS 不带任何运行库”的假设。

本修复只验证 Linux x64/glibc；Windows xclang 的 MDC 问题由独立的
[spdlog 源码兼容补丁](windows-mdc.md) 解决。
spdlog 仍有上游格式/lint 告警，修复运行时不会消除它们。
modules/import std 的模块路径仍需单独验证。
