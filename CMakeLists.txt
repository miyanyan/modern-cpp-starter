cmake_minimum_required(VERSION 3.31)
include(.cppkits/cmake/project.cmake)
project("${workspace_name}" VERSION 0.1.0 LANGUAGES CXX)
enable_testing()

find_package(fmt CONFIG REQUIRED)
cppkits_add_app(
    SOURCES src/main.cpp
    LIBRARIES fmt::fmt
    CXX_STANDARD 20
)
