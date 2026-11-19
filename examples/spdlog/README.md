# 真实项目验证：spdlog 1.17.0

验证日期：2026-11-19。上游：[gabime/spdlog](https://github.com/gabime/spdlog/tree/v1.17.0)。
固定 commit：79524ddd08a4ec981b7fea76afd08ee05f83755d。

直接使用上游源码和 CMake 构建 spdlog 共享库、示例与 compiled-library 测试，
不是只安装 spdlog port 或调用 header-only API。vcpkg 提供 fmt 12.2.1 与 Catch2 3.16.1。
默认使用未修改的上游源码；`--mdc-fix` 在独立 detached worktree 中应用本地兼容补丁。
clice 的本地配置作为未跟踪文件生成。

## 复现

在模板根目录执行（依赖现有模板配置）：

```powershell
pixi run --locked python tools/validate_spdlog.py msvc-dll
pixi run --locked -e xclang python tools/validate_spdlog.py xclang-dll
pixi run --locked -e xclang python tools/validate_spdlog.py xclang-linux
pixi run --locked -e xclang python tools/validate_spdlog.py xclang-dll --msvc-abi
```

按顺序运行，不能并发配置共享的 vcpkg 工作目录。源码放在 .tools/spdlog，
每种配置的产物、日志位于 build/spdlog/<profile>。
Linux 编译全部由 Windows xclang 完成；WSL Ubuntu 只执行测试，可通过 CPPKITS_WSL_DISTRO 改名。
Windows xclang 原始源码仍返回失败；添加 `--mdc-fix` 后完整测试通过，不忽略退出码。
Linux 配置已通过下述共享运行时修复恢复完整测试。

## 结果

| 配置 | 构建 | 上游测试 |
| --- | --- | --- |
| MSVC + spdlog/fmt DLL | 成功 | 184 个用例、669 条断言全部通过 |
| xclang/MinGW + spdlog/fmt DLL（原始源码） | 成功 | MDC 用例失败，线程内断言导致进程退出 0xc0000409 |
| xclang/MinGW + spdlog/fmt DLL（MDC 补丁） | 成功 | 183 用例、647 断言全部通过，退出 0 |
| xclang clang-cl + MSVC ABI/STL（原始源码） | 成功 | 184 用例、648 断言全部通过，退出 0 |
| Windows xclang → Linux x64 + .so | 成功 | 统一共享运行时后，179 用例、588 断言全部通过，退出 0 |

PE 导入表确认测试程序分别导入 spdlogd.dll/fmtd.dll 和 libspdlogd.dll/libfmtd.dll。
ELF 的 NEEDED 包含 libspdlogd.so.1.17、libfmtd.so.12、Catch2 共享库，RUNPATH 为 $ORIGIN。
Windows Catch2 按其 vcpkg port 的限制使用静态库，spdlog 和 fmt 仍为动态库。

### Windows xclang 失败范围

在 build/spdlog/xclang-dll/bin 中：

```powershell
./spdlog-utests.exe 'mdc formatter test-1' --order decl
./spdlog-utests.exe '~mdc*' --order decl
```

第一个命令稳定失败：预期 MDC 键值，实际格式化结果为空上下文。
第二个命令排除 5 个 MDC 用例后，178 个用例、640 条断言通过。
这只是问题定位，不表示完整测试通过，正式验证脚本没有排除任何用例。

llvm-nm 在 EXE 和 DLL 中都发现 mdc::get_context() 及其 context/guard 符号，
独立于 spdlog 的最小测试确认同一线程的 EXE/DLL 得到不同 TLS 地址。
将访问器移到 DLL 中非 inline 定义后，两端地址相同，线程隔离仍成立。
补丁及复现命令见 [Windows MDC 修复](../../docs/windows-mdc.md)。
补丁前后注册的测试列表完全相同；比 MSVC 少的一个用例是上游按编译器宏
排除的 daily_file_sink::daily_filename_calculator，不是本补丁跳过测试。

### Linux 原失败与修复

async_error_handler2 单独运行也会 SIGABRT；GDB 栈指向
libspdlogd.so 中 async_logger::backend_sink_it_ → __cxa_rethrow → terminate。
排除该用例后显示 178 个用例、587 条断言通过，但进程随后报
double free or corruption (out)，退出码仍为 134，不能记作通过。

后续最小跨 DSO 异常测试复现了旧配置退出 134；统一共享 libc++/libc++abi/libunwind 后通过。
已在模板中接入共享运行时并重建全部依赖，完整 spdlog 测试恢复，详见
[修复证据与使用方法](../../docs/linux-shared-runtime.md)。上述失败日志保留用于对照。

本轮也修正了验证脚本的部署逻辑：Catch2Main 的 .so 位于 debug/lib/manual-link，
需要递归收集共享库，不能只复制 debug/lib 顶层。修正后才运行到上述真实测试失败。

## clice 结果

```powershell
pixi run --locked python tools/check_spdlog.py msvc-dll
pixi run --locked -e xclang python tools/check_spdlog.py xclang-dll
pixi run --locked -e xclang python tools/check_spdlog.py xclang-linux
```

采用上游 .clang-format/.clang-tidy，未为让检查通过而改写源码或关闭规则。
格式检查：122 个文件，92 个需要调整；不执行格式化。

| 配置 | 编译单元 | 解析失败/编译错误 | lint findings |
| --- | --- | --- | --- |
| MSVC | 33 | 0 / 0 | 205 |
| xclang Windows | 33 | 0 / 0 | 214 |
| xclang Linux | 33 | 0 / 0 | 190 |

检查返回 1，不是全绿。MSVC 报告主要包含命名长度、容器访问检查及 deprecated API 等，
这些 findings 尚未逐项人工审查，不能把数量等同于确认的缺陷数量。
细节在每个 build/spdlog/<profile> 的 checks.json、format.*.txt、lint.*.txt。
GDB 栈及定位日志保存在 Linux 配置目录的 async-gdb.log、non-async-tests.log，
Windows MDC 定位日志为 mdc-repro.log、non-mdc-tests.log。

## 结论与边界

本模板已能为真实 C++ 库提供依赖、构建和测试环境，MSVC DLL 路线通过完整测试。
xclang Linux 已在共享运行时修复后通过完整运行测试；Windows xclang 应用 MDC 补丁后也通过。
没有跳过测试；原始源码保留用于对照，修改只在独立本地 worktree 中，未向上游提交或发送消息。
网络使用过现有代理与下载缓存；这是 Windows 本机验证，不代表干净机器或免代理安装验证。
