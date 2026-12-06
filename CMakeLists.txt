cmake_minimum_required(VERSION 3.31)
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/pixi.toml")
execute_process(COMMAND pixi workspace name get --manifest-path "${CMAKE_CURRENT_SOURCE_DIR}/pixi.toml"
    OUTPUT_VARIABLE workspace_name OUTPUT_STRIP_TRAILING_WHITESPACE
    COMMAND_ERROR_IS_FATAL ANY)
project("${workspace_name}" VERSION 0.1.0 LANGUAGES CXX)

find_package(fmt CONFIG REQUIRED)
set(app_target "${PROJECT_NAME}_app")
add_executable(${app_target} src/main.cpp)
set_target_properties(${app_target} PROPERTIES
    OUTPUT_NAME "${PROJECT_NAME}" RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/bin")
target_compile_features(${app_target} PRIVATE cxx_std_20)
target_link_libraries(${app_target} PRIVATE fmt::fmt)
include(.cppkits/cmake/deploy_runtime.cmake)
cppkits_deploy_runtime(${app_target} fmt::fmt)

enable_testing()
add_test(NAME ${PROJECT_NAME} COMMAND ${app_target})
add_custom_target(start COMMAND ${app_target} DEPENDS ${app_target} USES_TERMINAL VERBATIM)
