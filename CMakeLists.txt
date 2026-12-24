cmake_minimum_required(VERSION 3.20)
project(BreathOfFire3Recomp C CXX)

# This project never uses recomp-ui. The launcher is the Companion Launcher.
set(PSX_RECOMP_UI OFF CACHE BOOL "Never used in this project" FORCE)

set(PSXRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/psxrecomp" CACHE PATH "Shared engine")
include("${PSXRECOMP_ROOT}/cmake/PsxTitle.cmake")
psxrecomp_add_title()

# The one list of options, for the in-game settings. The launcher reads the same file.
find_package(Python3 REQUIRED COMPONENTS Interpreter)
set(_options "${CMAKE_CURRENT_BINARY_DIR}/options/bof3_options.inc")
add_custom_command(OUTPUT "${_options}"
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tools/gen_options.py"
            "${CMAKE_CURRENT_SOURCE_DIR}/options/options.json" "${_options}"
    DEPENDS options/options.json tools/gen_options.py VERBATIM)
set_property(SOURCE src/bof3_options.cpp APPEND PROPERTY OBJECT_DEPENDS "${_options}")
set_property(SOURCE src/bof3_options.cpp APPEND PROPERTY INCLUDE_DIRECTORIES "${CMAKE_CURRENT_BINARY_DIR}/options")
