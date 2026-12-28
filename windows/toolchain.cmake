# CMake toolchain file for the windows-* presets: the bundled 64-bit MinGW-w64 GCC.
# -static links libstdc++, libgcc and winpthread into the .exe, so programs run without
# any DLLs from the toolchain on PATH.
set(_tc_tools "${CMAKE_CURRENT_LIST_DIR}/tools")

set(CMAKE_C_COMPILER   "${_tc_tools}/gcc/bin/gcc.exe")
set(CMAKE_CXX_COMPILER "${_tc_tools}/gcc/bin/g++.exe")

set(CMAKE_EXE_LINKER_FLAGS_INIT "-static")
