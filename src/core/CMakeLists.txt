add_library(rf_core STATIC 
    core.c
    input.c
    scene_machine.c
)
target_include_directories(rf_core PUBLIC ${PROJECT_SOURCE_DIR}/src/core)
target_link_libraries(rf_core PUBLIC rf_pal)
