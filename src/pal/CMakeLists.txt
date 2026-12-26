add_library(rf_pal STATIC linux/pal_linux.c)
target_include_directories(rf_pal PUBLIC ${PROJECT_SOURCE_DIR}/include)
