# src/reconstructed — decompile-and-reconstruct target (Phase N).
# Separate from src/game (Phase M reimplementation, reference only).
add_executable(rf_reconstructed
    main.c
    hal/hal.c
    frame_tick.c
    frame_tick_stubs.c
)

target_include_directories(rf_reconstructed PRIVATE
    ${CMAKE_SOURCE_DIR}/include
    ${CMAKE_SOURCE_DIR}/src/reconstructed
)

# SDL2 via sdl2-config (present on this system) or pkg-config fallback.
find_package(PkgConfig QUIET)
if(PKG_CONFIG_FOUND)
    pkg_check_modules(SDL2 REQUIRED sdl2)
endif()

if(SDL2_FOUND)
    target_include_directories(rf_reconstructed PRIVATE ${SDL2_INCLUDE_DIRS})
    target_link_libraries(rf_reconstructed PRIVATE ${SDL2_LIBRARIES})
else()
    # Fallback: sdl2-config
    find_program(SDL2_CONFIG sdl2-config REQUIRED)
    execute_process(COMMAND ${SDL2_CONFIG} --cflags
                    OUTPUT_VARIABLE SDL2_CFLAGS OUTPUT_STRIP_TRAILING_WHITESPACE)
    execute_process(COMMAND ${SDL2_CONFIG} --libs
                    OUTPUT_VARIABLE SDL2_LIBS OUTPUT_STRIP_TRAILING_WHITESPACE)
    separate_arguments(SDL2_CFLAGS)
    separate_arguments(SDL2_LIBS)
    target_compile_options(rf_reconstructed PRIVATE ${SDL2_CFLAGS})
    target_link_options(rf_reconstructed PRIVATE ${SDL2_LIBS})
endif()

target_link_libraries(rf_reconstructed PRIVATE m)
