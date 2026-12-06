function(cppkits_deploy_runtime target)
    if(NOT CPPKITS_REQUIRE_SHARED_FMT)
        return()
    endif()
    if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
        foreach(runtime libc++ libc++abi libunwind)
            add_custom_command(TARGET ${target} POST_BUILD
                COMMAND ${CMAKE_COMMAND} -E copy_if_different
                    "$ENV{CPPKITS_LINUX_RUNTIME}/lib/${runtime}.so.1.0"
                    "$<TARGET_FILE_DIR:${target}>/${runtime}.so.1"
                VERBATIM)
        endforeach()
        set_target_properties(${target} PROPERTIES BUILD_WITH_INSTALL_RPATH TRUE INSTALL_RPATH "$ORIGIN")
    endif()

    foreach(dependency IN LISTS ARGN)
        if(NOT TARGET "${dependency}")
            continue()
        endif()
        get_target_property(type "${dependency}" TYPE)
        if(NOT type STREQUAL "SHARED_LIBRARY")
            if(dependency STREQUAL "fmt::fmt")
                message(FATAL_ERROR "Expected shared fmt, got ${type}")
            endif()
            continue()
        endif()
        if(WIN32)
            add_custom_command(TARGET ${target} POST_BUILD
                COMMAND ${CMAKE_COMMAND} -E copy_if_different
                    "$<TARGET_FILE:${dependency}>" "$<TARGET_FILE_DIR:${target}>"
                VERBATIM)
        elseif(CMAKE_SYSTEM_NAME STREQUAL "Linux")
            add_custom_command(TARGET ${target} POST_BUILD
                COMMAND ${CMAKE_COMMAND} -E copy_if_different
                    "$<TARGET_FILE:${dependency}>"
                    "$<TARGET_FILE_DIR:${target}>/$<TARGET_SONAME_FILE_NAME:${dependency}>"
                VERBATIM)
        endif()
    endforeach()
endfunction()
