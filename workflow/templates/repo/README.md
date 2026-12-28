# @PROJECT_NAME@

C/C++ code built with CMake and GCC on **Linux** and **Windows**. The compiler and all build tools come from the
`toolchain` git submodule ([c_cpp_toolchain](https://github.com/GirishTabaraddi/c_cpp_toolchain)), so nothing has to be installed
system-wide and everybody builds with the same versions.

---

## 1. Set up (once per clone)

Requirements: **git**, and an internet connection for the first install. (Windows: 64-bit Windows 10 1803+ or Windows 11. Linux: x86_64 with glibc 2.27+.)

| | Linux | Windows (Command Prompt) |
|---|---|---|
| Clone | `git clone --recurse-submodules <repo URL>` | same |
| Install the tools | `toolchain/linux/install.sh` | `toolchain\windows\install.cmd` |
| Check | `./ws.sh info` | `ws.cmd info` |

Cloned without `--recurse-submodules`? Run `git submodule update --init toolchain` first.
The install downloads about 330 MB and needs about 1.2 GB of disk. Details and troubleshooting: `toolchain/README.md`, `toolchain/linux/README.md`, `toolchain/windows/README.md`.

## 2. Commands (identical on both systems)

Run from the repo root. Linux: `./ws.sh <command>`. Windows (Command Prompt): `ws.cmd <command>`. Below, `ws` stands for either.

| Task | Command |
|---|---|
| Create a unit | `ws new <name> [--lang c\|cpp]` |
| Build a unit | `ws build <name> [-t debug\|release]` (omit the name for a menu; `--all` builds everything) |
| Build and run | `ws run <name> [-t release] [-- arguments for the program]` |
| Clean build output | `ws clean [-t all\|debug\|release]` |
| List units | `ws list` |
| Show configuration and tool versions | `ws info` |

### Units

A *unit* is one program: a folder in `@UNITS_DIR@/` with this layout.

```
@UNITS_DIR@/<name>/
├── inc/     headers (.h, .hpp); on the include path:  #include "my_header.h"
└── src/     sources: .c -> C, .cpp / .cc / .cxx -> C++ (mixing is fine); subfolders are fine
```

- Exactly one `main()` per unit. The executable is named after the folder (`<name>.exe` on Windows).
- Names: letters, digits, `_` and `-` (for example `two_sum`, `Exercise_03`). CMake's reserved names (`all`, `clean`, `build`, `test`, ...) are rejected.
- New or deleted files are picked up automatically; no CMake edit is needed.
- Output: `build/<preset>/bin/<name>/` where `<preset>` is `linux-debug`, `linux-release`, `windows-debug` or `windows-release`.
- Warnings are on (`-Wall -Wextra -Wpedantic`); the standards are C@C_STANDARD@ and C++@CXX_STANDARD@ (see `ws.json`).

## 3. VS Code

1. Install the recommended extensions: **C/C++** and **CMake Tools**.
2. Open the workspace file of your OS: **`@PROJECT_NAME@_linux.code-workspace`** or **`@PROJECT_NAME@_windows.code-workspace`**.
3. Pick a configure preset in the status bar (`linux-debug`, `linux-release`, `windows-debug`, `windows-release`).
4. **Terminal > Run Task**: *New unit*, *Build unit* (`Ctrl+Shift+B`), *Run unit*, *Clean build*.
5. Debug: select the unit as launch target in the CMake Tools status bar and press F5 (uses the bundled gdb; use a Debug build).

## 4. Folder structure

```
@PROJECT_NAME@/
├── toolchain/                    git submodule: compiler, CMake, Ninja, Python (downloaded on install) + the ws tool
├── @UNITS_DIR@/                  your code, one folder per unit
├── build/                        GENERATED, ignored by git
├── CMakeLists.txt                project() + ws_add_units() from the shared module
├── CMakePresets.json             includes the shared presets from toolchain/
├── ws.json                       this project's settings: units folder, C/C++ standard, default language
├── ws.sh, ws.cmd                 short launchers for toolchain/workflow/ws.*
├── .vscode/                      tasks, debug configuration, recommended extensions
├── @PROJECT_NAME@_linux.code-workspace, @PROJECT_NAME@_windows.code-workspace
├── .gitattributes, .gitignore
└── .gitmodules                   where the toolchain submodule comes from
```

| File | Why it exists |
|---|---|
| `toolchain/` | One shared repository for all projects. Each project records the exact commit it uses, so updating it elsewhere never changes this project unexpectedly. |
| `CMakePresets.json` | A preset is a named, saved `cmake` command line. This file includes the shared presets: generator (Ninja), build type, output folder, the bundled compiler (toolchain file) and the `PATH` for the bundled tools. VS Code and `ws` use the same definitions. |
| `CMakeLists.txt` | Defines the project and registers every unit as an executable; the logic is in the shared module. |
| `ws.json` | The few per-project settings. Both `ws` and CMake read it. |
| `*_linux.code-workspace`, `*_windows.code-workspace` | VS Code cannot switch some settings per OS (which `cmake` binary, the terminal `PATH`), so there is one workspace file per OS. |
| `.vscode/tasks.json`, `launch.json` | Per-OS blocks inside one file. |
| `.gitattributes` | LF line endings for `.sh`/`.py`, CRLF for `.cmd`, whatever OS committed them. |
| `.gitignore` | Keeps `build/` and caches out of git. (The tools downloaded into `toolchain/<os>/tools/` are ignored by the toolchain repository itself.) |

## 5. How a build works

1. `ws build <unit>` puts the bundled tools on `PATH` and runs `cmake --preset <os>-<type>` in the repo root.
2. CMake reads `CMakePresets.json` (which includes the shared presets), selects `toolchain/<os>/toolchain.cmake` (the bundled GCC; on Linux also a bundled glibc sysroot), then reads `CMakeLists.txt`, which reads `ws.json` and registers every folder of `@UNITS_DIR@/` as a target.
3. `cmake --build --preset <os>-<type> --target <unit>` compiles only the selected unit, so a half-finished unit never breaks another one.

## 6. Update the toolchain

```sh
git submodule update --remote toolchain
git add toolchain && git commit -m "Update toolchain"
toolchain/linux/install.sh          # Windows: toolchain\windows\install.cmd  (fetches tools whose pins changed)
```

Optional: `toolchain/linux/check_updates.sh` / `toolchain\windows\check_updates.cmd` show newer tool releases.

## 7. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `Toolchain not installed. Run: toolchain/...install...` | Run the install script for your OS (section 1). |
| `toolchain/` is empty | `git submodule update --init toolchain`. |
| `unit '...' not found` | The name must match the folder exactly; `ws list` shows the units. |
| `No unit given` | `build`/`run` without a name only show a menu in an interactive terminal. |
| `ws.cmd` not recognized in PowerShell | Use `.\ws.cmd`, or Command Prompt. |
| `Permission denied` on `ws.sh` | `chmod +x ws.sh toolchain/workflow/ws.sh`, and commit it with `git update-index --chmod=+x ws.sh`. |
| `$'\r': command not found` | CRLF in a `.sh` file; `git add --renormalize .` and re-checkout. |
| Odd build errors after changing `ws.json` or updating tools | `ws clean`, then build again. |
| VS Code finds no presets or the wrong CMake | Open the `.code-workspace` file of your OS, not just the folder. |
