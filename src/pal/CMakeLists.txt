add_library(rf_pal STATIC linux/pal_linux.c)
target_include_directories(rf_pal PUBLIC ${PROJECT_SOURCE_DIR}/include)

# Find SDL2 using pkg-config
find_package(PkgConfig REQUIRED)
pkg_check_modules(SDL2 REQUIRED sdl2)

target_include_directories(rf_pal PUBLIC ${SDL2_INCLUDE_DIRS})
target_link_libraries(rf_pal PUBLIC ${SDL2_LIBRARIES})
target_compile_options(rf_pal PRIVATE ${SDL2_CFLAGS_OTHER})
