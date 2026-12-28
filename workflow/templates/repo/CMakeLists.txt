cmake_minimum_required(VERSION 3.21)
project(@PROJECT_NAME@ LANGUAGES C CXX)

set(WS_WORKFLOW "${CMAKE_SOURCE_DIR}/toolchain/workflow/cmake/Workspace.cmake")
if(NOT EXISTS "${WS_WORKFLOW}")
    message(FATAL_ERROR "The toolchain submodule is missing. Run: git submodule update --init toolchain")
endif()
include("${WS_WORKFLOW}")

# One executable per folder in the units directory (see ws.json).
ws_add_units()
