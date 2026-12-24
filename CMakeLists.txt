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

# SDL3.dll for the launcher. The game has SDL3 inside its own program, so the launcher's Controller page would find no
# SDL3 and list no controller. This puts that same SDL3 into a DLL beside the game.
get_target_property(_sdl3 SDL3::SDL3-static IMPORTED_LOCATION)
if(NOT _sdl3)
    get_target_property(_sdl3 SDL3::SDL3-static IMPORTED_LOCATION_RELEASE)
endif()
if(WIN32 AND _sdl3 AND NOT TARGET SDL3::SDL3-shared)
    file(WRITE "${CMAKE_CURRENT_BINARY_DIR}/sdl3_dll.c" "/* empty: the library is the static SDL3, linked whole */\n")
    add_library(bof3_sdl3_dll SHARED "${CMAKE_CURRENT_BINARY_DIR}/sdl3_dll.c")
    target_link_options(bof3_sdl3_dll PRIVATE -Wl,--whole-archive "${_sdl3}" -Wl,--no-whole-archive -Wl,--export-all-symbols -s)
    target_link_libraries(bof3_sdl3_dll PRIVATE SDL3::SDL3-static)
    set_target_properties(bof3_sdl3_dll PROPERTIES OUTPUT_NAME SDL3 PREFIX ""
        RUNTIME_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}" ARCHIVE_OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/sdl3_dll")
    add_dependencies(psx-runtime bof3_sdl3_dll)
endif()
