# c_cpp_toolchain

A self-contained **GCC toolchain and build workflow for C and C++ projects**, for **Linux and Windows**, meant to be used as a **git submodule**.

Add it to any repository, run one install script, and anyone who clones that repository can build the same C and C++ code with the **same compiler, CMake, Ninja, debugger and Python**, without installing anything system-wide.

- **Small repository.** Only manifests and scripts are committed. The tools (about 330 MB of downloads per OS) are downloaded on first use, checked against pinned SHA-256 hashes and unpacked into a git-ignored folder.
- **Same compiler on both systems.** GCC 15.2.0 with gdb on Linux and on Windows.
- **Nothing needed from the host.** On Linux the compiler builds against a bundled glibc sysroot, so no `build-essential` / `libc6-dev` is required. On Windows the compiler is a self-contained 64-bit MinGW-w64.
- **One command line for everything.** `ws new | build | run | clean` behaves the same on both systems, and VS Code is configured for both.
- **Optional update scripts** check for newer tool releases and move the pins.

> **Quick start** (details per OS: [linux/README.md](linux/README.md), [windows/README.md](windows/README.md))
> ```sh
> git submodule add https://github.com/GirishTabaraddi/c_cpp_toolchain.git toolchain
> toolchain/linux/install.sh                 # Windows (Command Prompt): toolchain\windows\install.cmd
> toolchain/workflow/ws.sh init              # Windows: toolchain\workflow\ws.cmd init
> ./ws.sh new hello && ./ws.sh run hello     # Windows: ws.cmd new hello && ws.cmd run hello
> ```

---

## 1. What is installed

| Tool | Linux | Windows | Source |
|---|---|---|---|
| GCC + gdb | xPack GCC 15.2.0-1 (gdb 16.3) | xPack GCC 15.2.0-1, 64-bit MinGW-w64 (with `gdb.exe`) | github.com/xpack-dev-tools/gcc-xpack |
| C library | glibc 2.28 sysroot + Linux 6.12 kernel headers | (part of MinGW-w64) | conda-forge |
| CMake | 4.5.2 | 4.5.2 | github.com/Kitware/CMake |
| Ninja | 1.13.2 | 1.13.2 | github.com/ninja-build/ninja |
| Python (runs the `ws` tool) | 3.14.11 | 3.14.11 | github.com/astral-sh/python-build-standalone |

Installed size is about 1.2 GB (Linux) and 1.1 GB (Windows) per repository that uses the submodule.
Every archive is pinned by SHA-256 in `linux/tools.tsv` / `windows/tools.tsv`; a download whose hash does not match is rejected.

Properties of what you build:

- **Linux:** programs are linked against the bundled glibc 2.28 headers and libraries, with libstdc++ and libgcc linked statically. The highest glibc symbol version they need is **2.25** (checked on a C++20 program using threads, `<random>` and `<filesystem>`), so they run on x86_64 Linux systems with glibc 2.25 or newer.
- **Windows:** `.exe` files are linked statically (`-static`), so they need no DLLs from the toolchain.
- **Language standards:** C and C++ up to the standards GCC 15 supports; the defaults (C11, C++17) are set per repository in `ws.json`.

## 2. Use it in a project

### 2.1 Add it

```sh
cd MyProject
git submodule add https://github.com/GirishTabaraddi/c_cpp_toolchain.git toolchain
```

- The submodule path **must be `toolchain`**: the generated CMake presets and VS Code files refer to `toolchain/...`.
- This creates `.gitmodules` and records the current commit. The project is pinned to that commit until you move it (section 6), so a new release of this repository never changes an existing project by surprise.

### 2.2 Install the tools (once per clone)

| Linux | Windows (Command Prompt) |
|---|---|
| `toolchain/linux/install.sh` | `toolchain\windows\install.cmd` |

It downloads the pinned Python, then Python downloads, verifies and unpacks the rest into `toolchain/<os>/tools/`. Re-running it only fetches what changed. Details, requirements and troubleshooting: [linux/README.md](linux/README.md), [windows/README.md](windows/README.md).

### 2.3 Generate the project files

```sh
toolchain/workflow/ws.sh init             # Windows: toolchain\workflow\ws.cmd init
```

| Option | Default | Meaning |
|---|---|---|
| `--name NAME` | repo folder name | project name |
| `--units-dir DIR` | `source_code` | folder with your programs; any name works (`tasks`, `problems`, `exercises`, ...) |
| `--c-std {90,99,11,17,23}` | `11` | C standard |
| `--cxx-std {98,11,14,17,20,23}` | `17` | C++ standard |
| `--lang {c,cpp}` | `cpp` | language of new units when `ws new` gets no `--lang` |
| `--force` | off | overwrite existing files (by default existing files are skipped) |

### 2.4 Commit

```sh
git add -A
git commit -m "Add c_cpp_toolchain and build workflow"
```

`init` creates `ws.sh`; if you ran it on Windows, record the executable bit with `git update-index --chmod=+x ws.sh` before committing. The downloaded tools (`toolchain/<os>/tools/`) and `build/` are git-ignored; never commit them.

### 2.5 Clone a project that already uses it

```sh
git clone --recurse-submodules <project URL>
cd <project>
toolchain/linux/install.sh                # Windows: toolchain\windows\install.cmd
```

Cloned without `--recurse-submodules`? Run `git submodule update --init toolchain`.

## 3. Daily use

Run from the repo root. Linux: `./ws.sh <command>`. Windows (Command Prompt): `ws.cmd <command>`. Below, `ws` stands for either.

| Command | What it does |
|---|---|
| `ws new <name> [--lang c\|cpp]` | Creates `<units_dir>/<name>/inc/` and `src/main.c` or `src/main.cpp` |
| `ws build [<name>] [-t debug\|release] [--all]` | Configures and builds one unit (a numbered menu appears if `<name>` is omitted); `--all` builds every unit |
| `ws run [<name>] [-t debug\|release] [-- args...]` | Builds, then runs. Arguments after `--` go to your program; its exit code is returned |
| `ws clean [-t all\|debug\|release]` | Deletes `build/` (default), or only the debug or release folders |
| `ws list` | Lists the units with language and number of source files |
| `ws info` | Shows repo, configuration and the exact tool versions in use |
| `ws tools list` | Pinned versus installed versions |

### Units

```
<units_dir>/<name>/
├── inc/     headers (.h, .hpp); on the include path:  #include "my_header.h"
└── src/     sources: .c -> C, .cpp / .cc / .cxx -> C++ (mixing is fine); subfolders are fine
```

- Every folder with a `src/` becomes **one executable** named after the folder, so it needs exactly one `main()`.
- Names: letters, digits, `_` and `-` (`two_sum`, `Exercise_03`, `lesson3_perm_missing_elem`). CMake's reserved names (`all`, `clean`, `build`, `test`, ...) are rejected.
- New or deleted source files are picked up on the next build; no CMake edit is ever needed.
- Output: `build/<preset>/bin/<name>/<name>` (`.exe` on Windows); `<preset>` is `linux-debug`, `linux-release`, `windows-debug` or `windows-release`.
- Warnings are on (`-Wall -Wextra -Wpedantic`). Threads (`std::thread`) and `<math.h>` link automatically.

### Configuration: `ws.json` (in the project root)

```json
{ "units_dir": "source_code", "c_standard": 11, "cxx_standard": 17, "default_lang": "cpp" }
```

Both `ws` and CMake read it. After a change, the next build reconfigures; if something looks stale, run `ws clean`.

## 4. What lives where

### In the project (generated by `ws init`, owned by the project)

```
MyProject/
├── toolchain/                  this repository, as a submodule
├── source_code/                your units (name chosen with --units-dir)
├── build/                      generated, ignored by git
├── CMakeLists.txt              project() + ws_add_units() from the shared module
├── CMakePresets.json           includes the shared presets from toolchain/
├── ws.json                     per-project settings
├── ws.sh, ws.cmd               short launchers for toolchain/workflow/ws.*
├── .vscode/                    tasks (new/build/run/clean), debug config, recommended extensions
├── MyProject_linux.code-workspace, MyProject_windows.code-workspace
├── .gitattributes, .gitignore, README.md
└── .gitmodules
```

| File | Why it exists |
|---|---|
| `CMakePresets.json` | A preset is a named, saved `cmake` command line. This file only *includes* the shared presets (`linux-debug`, `linux-release`, `windows-debug`, `windows-release`) from `toolchain/workflow/cmake/presets.json`: generator, build type, output folder, toolchain file and `PATH`. VS Code (CMake Tools) and `ws` use the same definitions. |
| `CMakeLists.txt` | Three lines of content. The logic lives in the shared `Workspace.cmake`. |
| `*_linux.code-workspace`, `*_windows.code-workspace` | VS Code cannot switch some settings per OS (which `cmake` to use, the terminal `PATH`), so there is one workspace file per OS. Open the one for your system. |
| `.vscode/tasks.json`, `launch.json` | VS Code supports per-OS blocks in these files, so they are shared. |
| `.gitattributes` | LF for `.sh`/`.py`, CRLF for `.cmd`, whatever OS committed them. |

### In this repository

```
c_cpp_toolchain/
├── linux/
│   ├── tools.tsv            pinned tools: name, version, sha256, root, path, url
│   ├── install.sh           installs everything (bootstrap Python, then `ws tools sync`)
│   ├── toolchain.cmake      bundled GCC + sysroot + link flags for the linux-* presets
│   ├── check_updates.sh     optional
│   ├── update.sh            optional
│   └── tools/               GENERATED, git-ignored
├── windows/                 same, with install.cmd + install.ps1, check_updates.cmd, update.cmd
├── sources.json             where to look for newer releases (only used by the update scripts)
├── workflow/
│   ├── ws.py                the `ws` tool (init, new, build, run, clean, list, info, tools)
│   ├── tools.py             download / verify / unpack / update logic
│   ├── ws.sh, ws.cmd        launchers (use the Python from tools/)
│   ├── cmake/               Workspace.cmake (ws_add_units) and the shared presets.json
│   └── templates/           files that `ws init` copies, and the main.c / main.cpp starters
├── VERSION  LICENSE  .gitignore  .gitattributes
```

## 5. How it works

1. `install.sh` / `install.cmd` downloads the pinned **Python**, verifies its SHA-256 and unpacks it. Then `ws tools sync` (running on that Python, one implementation for both OSes) downloads, verifies and unpacks the remaining tools listed in `tools.tsv`. A small marker file records what is installed, so re-runs skip finished work and a changed pin is detected.
2. `ws build <unit>` puts the tool folders on `PATH` and runs `cmake --preset <os>-<type>` in the project root, then `cmake --build --preset <os>-<type> --target <unit>`.
3. The preset selects `toolchain/<os>/toolchain.cmake`, which points CMake at the bundled GCC (and, on Linux, the sysroot).
4. `CMakeLists.txt` calls `ws_add_units()`, which reads `ws.json`, scans the units folder and creates one executable per unit.

## 6. Keep it up to date

**In a project** (moves the pointer to a newer commit of this repository):

```sh
git submodule update --remote toolchain
git add toolchain && git commit -m "Update toolchain"
toolchain/linux/install.sh          # fetches tools whose pins changed
```

**Tool versions** (optional scripts, run in a clone of this repository or in a project's `toolchain/` folder):

| | Linux | Windows |
|---|---|---|
| Show tools with a newer release | `linux/check_updates.sh` (exit code 10 = updates available) | `windows\check_updates.cmd` |
| Move the pins and install | `linux/update.sh [tool ...]` | `windows\update.cmd [tool ...]` |

`update` changes **both** `linux/tools.tsv` and `windows/tools.tsv` and installs the result for the current OS. Archives are checked against the publisher's checksum file where one exists (CMake, xPack GCC, Python); Ninja publishes none, so its hash is recorded from the download. The `sysroot` is pinned by hand.
Then commit the manifests in this repository and update the pointer in your projects. The check reads GitHub's release pages (no API key, no rate limit) and may need adjusting if GitHub changes them, which is why these scripts are optional.

To add or change a tool by hand: edit its line in `tools.tsv` (leave `sha256` empty) and run `install.sh pin <name>` to fill in the hash, then `install.sh`.

## 7. Limits

- x86_64 Linux and 64-bit Windows only (no macOS, no ARM).
- One executable per unit; no shared libraries between units, no unit-test or install step. Add such things to the project's own `CMakeLists.txt` after `ws_add_units()`.
- Only the Ninja generator is supported.
- The first install needs internet access. Behind a proxy, set `HTTPS_PROXY` (and `HTTP_PROXY`).
- If an upstream download link ever disappears, mirror the archive (for example as a release asset of this repository) and change the `url` in `tools.tsv`; the hash stays the same.

## 8. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `Toolchain not installed. Run: toolchain/linux/install.sh` | The tools were not downloaded in this clone. Run the installer for your OS. |
| `toolchain` folder is empty | `git submodule update --init toolchain`. |
| `checksum mismatch` | The download was corrupted or the upstream file changed. Retry; if it persists, do not use the file and check the manifest. |
| `unit '...' not found` | The name must match the folder exactly; `ws list` shows the units. |
| `No unit given` | `build`/`run` without a name show a menu only in an interactive terminal. |
| `'<name>' is reserved` | Pick another name; it clashes with a CMake target. |
| Strange build errors after changing `ws.json` or tools | `ws clean`, then build again. |
| VS Code: CMake Tools finds no presets or the wrong CMake | Open the `.code-workspace` file of your OS, not just the folder. |
| Corporate proxy, download fails | Set `HTTPS_PROXY` / `HTTP_PROXY`; or download the archives by hand into `<os>/tools/.cache/` under the names in `tools.tsv`: files whose hash matches are reused. |

More in [linux/README.md](linux/README.md) and [windows/README.md](windows/README.md).

## 9. License

The scripts and workflow in this repository are MIT licensed (see `LICENSE`). The downloaded tools remain under their own licenses (GCC and gdb: GPL with runtime-library exceptions; CMake: BSD 3-Clause; Ninja: Apache 2.0; Python: PSF; glibc: LGPL).
