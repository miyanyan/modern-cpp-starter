function(cppkits_deploy_runtime target dependency)
    option(CPPKITS_REQUIRE_SHARED_FMT "Require and deploy a shared fmt library" OFF)
    if(CPPKITS_REQUIRE_SHARED_FMT)
        get_target_property(fmt_type ${dependency} TYPE)
        if(NOT fmt_type STREQUAL "SHARED_LIBRARY")
            message(FATAL_ERROR "Expected shared fmt, got ${fmt_type}")
        endif()
        if(WIN32)
            add_custom_command(TARGET ${target} POST_BUILD
                COMMAND ${CMAKE_COMMAND} -E copy_if_different
                    "$<TARGET_FILE:${dependency}>" "$<TARGET_FILE_DIR:${target}>"
                VERBATIM)
        elseif(CMAKE_SYSTEM_NAME STREQUAL "Linux")
            foreach(runtime "libc++" "libc++abi" "libunwind")
                add_custom_command(TARGET ${target} POST_BUILD
                    COMMAND ${CMAKE_COMMAND} -E copy_if_different
                        "$ENV{CPPKITS_LINUX_RUNTIME}/lib/${runtime}.so.1.0"
                        "$<TARGET_FILE_DIR:${target}>/${runtime}.so.1"
                    VERBATIM)
            endforeach()
            set_target_properties(${target} PROPERTIES
                BUILD_WITH_INSTALL_RPATH TRUE INSTALL_RPATH "$ORIGIN")
            add_custom_command(TARGET ${target} POST_BUILD
                COMMAND ${CMAKE_COMMAND} -E copy_if_different
                    "$<TARGET_FILE:${dependency}>"
                    "$<TARGET_FILE_DIR:${target}>/$<TARGET_SONAME_FILE_NAME:${dependency}>"
                VERBATIM)
        endif()
    endif()
endfunction()
