# Tests

应用的最小测试由根目录 CMakeLists.txt 中的 CTest 定义，`pixi run test` 会执行它。
可以在本目录添加自己的 C++ 测试，并在 CMake 中注册。

integration/ 是模板自身的集成验证，不会在普通提交钩子中自动运行：

```powershell
# 先生成 MSVC DLL、xclang DLL 和 Linux 共享库产物
pixi run test-dll
pixi run -e xclang test-dll
pixi run -e xclang test-linux
pixi run python tests/integration/verify_dll.py
pixi run python tests/integration/verify_linux.py
```

脚本检查动态库导入及缺库失败/补库成功，依赖 xclang 的 LLVM 工具；Linux 验证还需要 WSL。
脚本针对示例 hello 和 fmt 命名，替换示例后应相应修改或删除这些模板测试。
