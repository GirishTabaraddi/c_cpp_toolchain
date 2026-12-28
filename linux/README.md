# Linux setup

Installs the toolchain into `linux/tools/` (git-ignored) and explains daily use on Linux.
General information about the repository: [../README.md](../README.md).

## 1. Requirements

| | |
|---|---|
| System | x86_64 Linux with **glibc 2.27 or newer** (Ubuntu 18.04+, Debian 10+, Fedora, Arch, ...). The bundled tools need it; check with `ldd --version`. |
| Commands | `bash`, `curl` or `wget`, `tar`, `sha256sum` (all standard), and `git` |
| Disk | about 330 MB download, about 1.2 GB installed per project |
| Network | internet access during the first install and for updates |
| **Not needed** | `gcc`, `g++`, `build-essential`, `libc6-dev`, `cmake`, `ninja`, `gdb`, system Python |

## 2. Set up a project (step by step)

```sh
# 1. add the submodule; the folder name must be "toolchain"
cd MyProject
git submodule add https://github.com/GirishTabaraddi/c_cpp_toolchain.git toolchain

# 2. install the tools (about a minute on a fast connection)
toolchain/linux/install.sh

# 3. generate the project files (CMake, presets, VS Code, README, ws.sh, ...)
toolchain/workflow/ws.sh init --cxx-std 17

# 4. try it
./ws.sh new hello
./ws.sh run hello

# 5. commit
git add -A
git commit -m "Add c_cpp_toolchain and build workflow"
```

What the installer does:

1. Downloads the pinned **Python** into `linux/tools/python/` and verifies its SHA-256.
2. Python then downloads, verifies and unpacks **CMake**, **Ninja**, **GCC + gdb** and the **glibc sysroot** (in the order of `tools.tsv`).
3. Writes a marker per tool. Running `install.sh` again does nothing for finished tools; a changed pin reinstalls only that tool.

Nothing outside `linux/tools/` is touched, and no root rights are needed.

### Clone of an existing project

```sh
git clone --recurse-submodules <project URL>
cd <project>
toolchain/linux/install.sh
```

Without `--recurse-submodules`: `git submodule update --init toolchain` first.

## 3. What gets installed

| Folder in `linux/tools/` | Content | Size |
|---|---|---|
| `python/` | Python 3.14.11 (runs `ws`) | 234 MB |
| `cmake/` | CMake 4.5.2 | 215 MB |
| `ninja/` | Ninja 1.13.2 | < 1 MB |
| `gcc/` | GCC 15.2.0 (`gcc`, `g++`, `gfortran`), binutils, **gdb 16.3**, gcov, gprof, ASan/UBSan libraries | 459 MB |
| `sysroot/` | glibc 2.28 headers and libraries, Linux 6.12 kernel headers | 267 MB |

## 4. Daily use

Run from the project root:

```sh
./ws.sh new two_sum                  # C++ unit  (source_code/two_sum/{inc,src})
./ws.sh new bubble_sort --lang c     # C unit
./ws.sh build two_sum                # configure + build (Debug)
./ws.sh run two_sum -t release       # build + run
./ws.sh run parser -- input.txt -v   # arguments after -- go to your program
./ws.sh build --all
./ws.sh clean                        # delete build/   (clean -t debug | release for one type)
./ws.sh list                         # units
./ws.sh info                         # tool versions in use
```

Binaries are in `build/linux-debug/bin/<unit>/<unit>` and `build/linux-release/bin/<unit>/<unit>`. All commands, unit rules and `ws.json` are described in [../README.md](../README.md).

Optional: to use the bundled tools by hand in your own terminal:

```sh
export PATH="$PWD/toolchain/linux/tools/gcc/bin:$PWD/toolchain/linux/tools/cmake/bin:$PWD/toolchain/linux/tools/ninja:$PATH"
```

(Plain `gcc` then needs `--sysroot=$PWD/toolchain/linux/tools/sysroot` to be independent of the host's headers; `ws` and the presets do that for you.)

## 5. VS Code

1. Install the recommended extensions when VS Code offers them: **C/C++** and **CMake Tools**.
2. Open **`<project>_linux.code-workspace`** (File > Open Workspace from File). It points CMake Tools at the bundled CMake and sets the terminal `PATH`.
3. Choose the configure preset `linux-debug` or `linux-release` in the status bar.
4. **Terminal > Run Task**: *New unit*, *Build unit* (also `Ctrl+Shift+B`), *Run unit*, *Clean build*.
5. Debug: select the unit as launch target in the CMake Tools status bar, then F5 (**Debug selected CMake target**). It uses the bundled gdb. Use a Debug build.

## 6. How the Linux build is isolated from the host

`linux/toolchain.cmake` (selected by the `linux-*` presets) sets:

- `CMAKE_C_COMPILER` / `CMAKE_CXX_COMPILER` to the bundled GCC;
- `CMAKE_SYSROOT` to `linux/tools/sysroot`, so headers, `crt1.o`, `libc` and `libm` come from the bundle, not from `/usr/include`;
- linker flags `-static-libstdc++ -static-libgcc`, so the program does not depend on the host's libstdc++.

Result: a program needs only `libc`, `libm` and `libpthread` from the machine it runs on, and **glibc 2.25 or newer**. This was verified by building a C++20 program (threads, `<random>`, `<filesystem>`) with the host's `/usr/include` hidden.

Sanitizers (`-fsanitize=address,undefined`) work with this setup if you also link `-ldl -lrt -lpthread`; the toolchain file already adds the needed `-rpath-link`.

## 7. Update

Optional, see also the main README:

```sh
linux/check_updates.sh        # lists tools with a newer release (exit code 10 = updates available)
linux/update.sh               # moves the pins (Linux and Windows manifests) and installs
linux/update.sh gcc cmake     # only these tools
```

If `update.sh` reports that **Python** was updated: delete `linux/tools/python` and run `linux/install.sh` once (the running Python cannot replace itself).

Other maintenance commands (they run after the Python bootstrap): `linux/install.sh list`, `linux/install.sh pin <tool>`, `linux/install.sh sync --force` (reinstall everything).

To remove everything that was downloaded: `rm -rf toolchain/linux/tools`.

## 8. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `'tar' is required` / `curl or wget is required` | Install them (`sudo apt install tar curl`). |
| `checksum mismatch for the Python download` | Corrupted download or changed upstream file. Run again; if it persists, do not use it. |
| `./python3: ... GLIBC_2.xx not found` | The host's glibc is older than 2.27. Use a newer distribution or a container. |
| Download fails behind a proxy | `export HTTPS_PROXY=http://host:port` (and `HTTP_PROXY`) before running the installer. Or place the archives, named as in `tools.tsv`, in `linux/tools/.cache/` (the Python archive as `python.tar.gz`). |
| `Toolchain not installed` from `ws.sh` | Run `toolchain/linux/install.sh`. |
| `Permission denied` running a script | The executable bit was lost: `chmod +x toolchain/linux/*.sh toolchain/workflow/ws.sh ws.sh`. |
| `$'\r': command not found` | A `.sh` file has CRLF line endings (copied from Windows). `git add --renormalize .` or `sed -i 's/\r$//' file`. |
| `gdb` says it cannot find source files or the program does not start | Use a Debug build (`-t debug`) and run gdb from the project root. |
| Disk full during install | Needs about 1.2 GB plus about 330 MB for the temporary download cache (deleted afterwards). |
