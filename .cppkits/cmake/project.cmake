include("${CMAKE_CURRENT_LIST_DIR}/deploy_runtime.cmake")

set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/pixi.toml")
execute_process(COMMAND pixi workspace name get --manifest-path "${CMAKE_CURRENT_SOURCE_DIR}/pixi.toml"
    OUTPUT_VARIABLE workspace_name OUTPUT_STRIP_TRAILING_WHITESPACE
    COMMAND_ERROR_IS_FATAL ANY)
set(app_target "${workspace_name}_app")

function(cppkits_add_app)
    cmake_parse_arguments(PARSE_ARGV 0 APP "" "CXX_STANDARD" "SOURCES;LIBRARIES")
    if(APP_UNPARSED_ARGUMENTS OR NOT APP_SOURCES OR "CXX_STANDARD" IN_LIST APP_KEYWORDS_MISSING_VALUES)
        message(FATAL_ERROR "Expected cppkits_add_app(SOURCES <files> [LIBRARIES <libraries>] [CXX_STANDARD <standard>])")
    endif()
    if(NOT DEFINED APP_CXX_STANDARD)
        set(APP_CXX_STANDARD 20)
    endif()

    add_executable(${app_target} ${APP_SOURCES})
    set_target_properties(${app_target} PROPERTIES
        OUTPUT_NAME "${PROJECT_NAME}" RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/bin")
    target_compile_features(${app_target} PRIVATE cxx_std_${APP_CXX_STANDARD})
    target_link_libraries(${app_target} PRIVATE ${APP_LIBRARIES})
    cppkits_deploy_runtime(${app_target} ${APP_LIBRARIES})
    add_test(NAME ${PROJECT_NAME} COMMAND ${app_target})
    add_custom_target(start COMMAND ${app_target} DEPENDS ${app_target} USES_TERMINAL VERBATIM)
endfunction()
