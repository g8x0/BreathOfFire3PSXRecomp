cmake_minimum_required(VERSION 3.20)
project(BreathOfFire3Recomp C CXX)

# This project never uses recomp-ui. The launcher is the Companion Launcher.
set(PSX_RECOMP_UI OFF CACHE BOOL "Never used in this project" FORCE)

set(PSXRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/psxrecomp" CACHE PATH "Shared engine")
include("${PSXRECOMP_ROOT}/cmake/PsxTitle.cmake")
psxrecomp_add_title()
