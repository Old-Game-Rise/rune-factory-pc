add_executable(rf main.c triggers.c savegame.c)
target_link_libraries(rf PRIVATE rf_core rf_pal)
