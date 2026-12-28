# CMake toolchain file for the linux-* presets: the bundled GCC, compiled against the bundled
# glibc sysroot, with libstdc++ and libgcc linked statically. Nothing from the host's
# development packages (libc6-dev, build-essential) is used.
set(_tc_tools "${CMAKE_CURRENT_LIST_DIR}/tools")

set(CMAKE_C_COMPILER   "${_tc_tools}/gcc/bin/gcc")
set(CMAKE_CXX_COMPILER "${_tc_tools}/gcc/bin/g++")
set(CMAKE_SYSROOT      "${_tc_tools}/sysroot")

# rpath-link lets the linker resolve libraries that sanitizer runtimes depend on (librt, libdl).
set(CMAKE_EXE_LINKER_FLAGS_INIT
    "-static-libstdc++ -static-libgcc -Wl,-rpath-link,${_tc_tools}/sysroot/lib64:${_tc_tools}/sysroot/usr/lib64")
