add_library(rf_pal STATIC
    linux/pal_linux.c
    asset.c
    audio.c
    sprite.c
    fs_index.c
)
target_include_directories(rf_pal PUBLIC ${PROJECT_SOURCE_DIR}/include)
target_include_directories(rf_pal PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})

# Find SDL2 using pkg-config
find_package(PkgConfig REQUIRED)
pkg_check_modules(SDL2 REQUIRED sdl2)
pkg_check_modules(CJSON REQUIRED libcjson)

target_include_directories(rf_pal PUBLIC ${SDL2_INCLUDE_DIRS})
target_include_directories(rf_pal PUBLIC ${CJSON_INCLUDE_DIRS})
target_link_libraries(rf_pal PUBLIC ${SDL2_LIBRARIES})
target_link_libraries(rf_pal PUBLIC ${CJSON_LIBRARIES})
target_compile_options(rf_pal PRIVATE ${SDL2_CFLAGS_OTHER})
target_compile_options(rf_pal PRIVATE ${CJSON_CFLAGS_OTHER})
