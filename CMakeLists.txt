cmake_minimum_required(VERSION 3.31)
project(miyan_cppkits VERSION 0.1.0 LANGUAGES CXX)
find_package(fmt CONFIG REQUIRED)
add_executable(hello src/main.cpp)
target_compile_features(hello PRIVATE cxx_std_20)
target_link_libraries(hello PRIVATE fmt::fmt)
option(CPPKITS_REQUIRE_SHARED_FMT "Require and deploy a shared fmt library" OFF)
if(CPPKITS_REQUIRE_SHARED_FMT)
    get_target_property(fmt_type fmt::fmt TYPE)
    if(NOT fmt_type STREQUAL "SHARED_LIBRARY")
        message(FATAL_ERROR "Expected shared fmt, got ${fmt_type}")
    endif()
    if(WIN32)
        add_custom_command(TARGET hello POST_BUILD
            COMMAND ${CMAKE_COMMAND} -E copy_if_different
                "$<TARGET_FILE:fmt::fmt>" "$<TARGET_FILE_DIR:hello>"
            VERBATIM)
    elseif(CMAKE_SYSTEM_NAME STREQUAL "Linux")
        foreach(runtime "libc++" "libc++abi" "libunwind")
            add_custom_command(TARGET hello POST_BUILD
                COMMAND ${CMAKE_COMMAND} -E copy_if_different
                    "$ENV{CPPKITS_LINUX_RUNTIME}/lib/${runtime}.so.1.0"
                    "$<TARGET_FILE_DIR:hello>/${runtime}.so.1"
                VERBATIM)
        endforeach()
        set_target_properties(hello PROPERTIES
            BUILD_WITH_INSTALL_RPATH TRUE INSTALL_RPATH "$ORIGIN")
        add_custom_command(TARGET hello POST_BUILD
            COMMAND ${CMAKE_COMMAND} -E copy_if_different
                "$<TARGET_FILE:fmt::fmt>"
                "$<TARGET_FILE_DIR:hello>/$<TARGET_SONAME_FILE_NAME:fmt::fmt>"
            VERBATIM)
    endif()
endif()
enable_testing()
add_test(NAME hello COMMAND hello)
set_tests_properties(hello PROPERTIES PASS_REGULAR_EXPRESSION "Hello, modern C\\+\\+!")
