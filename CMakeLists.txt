cmake_minimum_required(VERSION 3.16)
project(rf_pc C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_compile_options(-Wall -Wextra -Werror)

add_subdirectory(src)
