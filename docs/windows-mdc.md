# Windows xclang：spdlog MDC 跨 DLL 修复

2026-11-19，xclang 23.1.5.2 / Clang 23.1.5，目标 x86_64-w64-mingw32。
spdlog 1.17.0 固定版本及依赖见 [真实库验证](../examples/spdlog/README.md)。

## 不修改第三方源码：MSVC ABI 路线

实测可用：仍使用 xclang 的 Clang 23.1.5，但用 `clang-cl` 和
`x86_64-pc-windows-msvc`，选择 MSVC 标准库并使用匹配的动态 CRT。
原始 spdlog tracked 文件未修改，184 用例、648 断言全部通过，退出 0。
独立最小测试的原 inline 版本也通过，同线程共享上下文且线程间隔离。

```powershell
pixi run --locked -e xclang python tools/validate_spdlog.py xclang-dll --msvc-abi
pixi run --locked -e xclang python tests/integration/verify_mdc_boundary.py --msvc-abi
```

这条路线需要本机 Visual Studio C++ 工具和 Windows SDK；fmt/Catch2 使用
vcpkg `x64-windows` 的 MSVC 构建，spdlog/测试由 xclang 编译。
不能混用原 MinGW ABI 的依赖，也不声称全部依赖由 xclang 构建。
当前作为验证脚本的可选配置接入，未替换模板现有 MinGW preset。
日志为 `build/spdlog/xclang-dll-msvc-abi/validation.log`。

当前 Debug 配置的关键选项：

- `CMAKE_CXX_COMPILER=.../clang-cl.exe`、`CMAKE_CXX_COMPILER_TARGET=x86_64-pc-windows-msvc`。
- `/EHsc /clang:-stdlib=platform`：开启异常，使用 MSVC STL。xclang 默认 libc++
  与 MSVC 构建的 fmt 暴露的 `std::string` ABI 不匹配，单改 target 会链接失败。
- `/MDd` 和 `/NODEFAULTLIB:ucrt.lib`：使用 Debug CRT，并按 xclang 配置文件中的
  说明排除其默认注入的 release UCRT。后一个选项只用于本 Debug 验证，不能照搬到 Release。

### 应归因于哪一层

这是 spdlog 的类内 inline TLS 访问器与 Clang MinGW DLL 语义之间的兼容问题，
不是已经证实的 xclang 独有回归。与本机版本相同的 LLVM commit 中，
[SemaDeclCXX.cpp](https://github.com/llvm/llvm-project/blob/392dfff97d29b59d77e5cac6d4b6ef2585fe7117/clang/lib/Sema/SemaDeclCXX.cpp#L6731)
明确跳过 MinGW 类上 DLL 属性向此类 inline 成员的传播；
[TargetInfo.h](https://github.com/llvm/llvm-project/blob/392dfff97d29b59d77e5cac6d4b6ef2585fe7117/clang/include/clang/Basic/TargetInfo.h#L1358)
按目标环境选择这一行为。

最小测试中 `-fno-inline`、`-fms-extensions`、`-fms-compatibility-version=19.40`
均未解决；`-fms-compatibility` 还导致当前 MinGW 头文件编译错误。
未找到保持现有 MinGW ABI 且仅靠现成参数即可修复的开关。
若必须保留 MinGW 又不修改库源码，需要研究并维护 Clang 语义补丁，统一重建、
验证 DLL 内联函数/TLS/模板和 ABI 兼容性；本轮未实现或验证这种编译器补丁。

## 原因和处理

原始 `mdc::get_context()` 在类内定义，内部保存 `static thread_local` map。
本配置下 EXE 和 DLL 都生成了自己的访问器及 TLS；EXE 的 put 写入一份 map，
DLL 的 formatter 读取另一份，因此 `%&` 输出为空。
类上的 `__declspec(dllimport/dllexport)` 没有使这个 inline 访问器共享存储。

独立最小示例不依赖 spdlog/fmt：原始 inline 访问器返回不同地址，退出 1；
改成 DLL 内非 inline 定义后，同线程地址相同、读写一致，工作线程保持独立，退出 0。
这确认了当前工具链的行为，但不据此判断所有 MinGW 版本或上游 LLVM 是否都有同样问题。

[补丁](../examples/spdlog/mdc-shared-context.patch) 将 compiled-library 模式的
`get_context()` 在头文件中改成声明，在 `src/spdlog.cpp` 中唯一地定义。
header-only 模式保留原内联实现；`SPDLOG_NO_TLS` 模式不引入 MDC 定义。
这是库源码层面的兼容修复，未修改 xclang 编译器或全局编译选项。

修复后的 PE 导出表包含 `_ZN6spdlog3mdc11get_contextEv`，测试 EXE 的导入表引用它。
消费者与 DLL 应一起使用补丁版本重建，避免旧头文件继续生成私有上下文。
该补丁固定用于上述 spdlog 版本，尚未提交上游。

## 使用和验证

在模板根目录执行：

```powershell
pixi run --locked -e xclang python tools/validate_spdlog.py xclang-dll --mdc-fix
pixi run --locked -e xclang python tests/integration/verify_mdc_boundary.py
```

原始源码保留在 `.tools/spdlog`。修复脚本创建独立 detached worktree
`.tools/spdlog-mdc`，校验 commit 和已有差异，遇到未知修改会停止而不覆盖。
产物和完整日志位于 `build/spdlog/xclang-dll-mdc/validation.log`。
省略 `--mdc-fix` 可继续验证未修改的上游版本及复现失败。

| 应用补丁后的配置 | 用例 | 断言 | 进程退出码 |
| --- | ---: | ---: | ---: |
| Windows xclang DLL | 183 | 647 | 0 |
| MSVC DLL | 184 | 669 | 0 |
| Windows xclang → Linux .so | 179 | 588 | 0 |

没有过滤或跳过测试。Windows xclang 补丁前后注册的测试名称完全一致，
包含全部 5 个 MDC 用例。与 MSVC 的数量差异来自上游
`tests/test_daily_logger.cpp` 的编译器宏判断，排除了一个 regex 相关用例。
MSVC/Linux 的回归命令使用相应 profile 并追加 `--mdc-fix`，按顺序执行。

原 clice 报告针对未修改源码；本次运行测试通过不表示上游格式/lint findings 已清零。
