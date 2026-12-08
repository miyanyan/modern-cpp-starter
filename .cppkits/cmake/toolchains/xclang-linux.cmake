# Set this in the chainloaded file so it also reaches every port configure.
set(CMAKE_SYSTEM_NAME Linux)
set(XCLANG_TARGET x86_64-unknown-linux-gnu)
include("$ENV{CPPKITS_XCLANG_TOOLCHAIN}")

# xclang's default static, hidden libc++abi in every DSO splits exception state.
# All C++ objects and DSOs must instead share these headers and runtime DSOs.
if(NOT DEFINED ENV{CPPKITS_LINUX_RUNTIME})
    message(FATAL_ERROR "Missing CPPKITS_LINUX_RUNTIME from the cppkits vcpkg toolchain")
endif()
file(TO_CMAKE_PATH "$ENV{CPPKITS_LINUX_RUNTIME}" _cppkits_runtime)
string(APPEND CMAKE_CXX_FLAGS_INIT " -nostdinc++ -isystem \"${_cppkits_runtime}/include/c++/v1\"")
foreach(_kind EXE SHARED MODULE)
    string(APPEND CMAKE_${_kind}_LINKER_FLAGS_INIT
        " -nostdlib++ --unwindlib=none -L\"${_cppkits_runtime}/lib\" -lc++ -lc++abi -lunwind")
endforeach()
