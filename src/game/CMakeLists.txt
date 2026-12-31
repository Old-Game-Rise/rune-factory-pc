add_executable(rf main.c triggers.c savegame.c walkability.c collision.c map_loader.c map_render.c model_loader.c model_math.c model_render.c anim_loader.c anim_play.c entity.c)
target_link_libraries(rf PRIVATE rf_core rf_pal m)
