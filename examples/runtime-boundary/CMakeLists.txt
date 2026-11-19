cmake_minimum_required(VERSION 3.31)
project(runtime_boundary LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_BUILD_WITH_INSTALL_RPATH ON)
set(CMAKE_INSTALL_RPATH "$ORIGIN")
find_package(Threads REQUIRED)
add_library(boundary SHARED library.cpp)
add_executable(boundary_test main.cpp)
target_link_libraries(boundary_test PRIVATE boundary Threads::Threads)
foreach(runtime "libc++" "libc++abi" "libunwind")
    add_custom_command(TARGET boundary_test POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "$ENV{CPPKITS_LINUX_RUNTIME}/lib/${runtime}.so.1.0"
            "$<TARGET_FILE_DIR:boundary_test>/${runtime}.so.1"
        VERBATIM)
endforeach()
