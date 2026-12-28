# Windows setup

Installs the toolchain into `windows\tools\` (git-ignored) and explains daily use on Windows.
General information about the repository: [../README.md](../README.md).

> **Status:** the downloads, checksums and the unpacked layout of every Windows archive were verified (`gcc.exe`, `g++.exe`, `gdb.exe`, `cmake.exe`, `ninja.exe`, `python.exe` are where the scripts expect them). The PowerShell installer, the `.cmd` launchers and the static linking have not been run on a real Windows machine yet. If something fails on your first run, note the message and see section 8; delete this note once it works for you.

## 1. Requirements

| | |
|---|---|
| System | 64-bit **Windows 10 (version 1803 or later)** or Windows 11 |
| Built in | PowerShell 5.1 and `tar.exe` (both ship with Windows 10/11) |
| You install | **Git for Windows** (and optionally Visual Studio Code) |
| Disk | about 310 MB download, about 1.1 GB installed per project |
| Network | internet access during the first install and for updates |
| **Not needed** | MinGW, MSYS2, Visual Studio, CMake, Ninja, Python, Administrator rights |

Use **Command Prompt** (`cmd.exe`) for the commands below. In PowerShell, start commands with `.\` (for example `.\ws.cmd`).

## 2. Set up a project (step by step)

```bat
REM 1. add the submodule; the folder name must be "toolchain"
cd MyProject
git submodule add https://github.com/GirishTabaraddi/c_cpp_toolchain.git toolchain

REM 2. install the tools
toolchain\windows\install.cmd

REM 3. generate the project files (CMake, presets, VS Code, README, ws.cmd, ...)
toolchain\workflow\ws.cmd init --cxx-std 17

REM 4. try it
ws.cmd new hello
ws.cmd run hello

REM 5. commit (if you also build on Linux, make the Linux launcher executable first)
git add -A
git update-index --chmod=+x ws.sh
git commit -m "Add c_cpp_toolchain and build workflow"
```

What the installer does:

1. `install.cmd` starts `install.ps1` with `-ExecutionPolicy Bypass` for that one process only (no system setting is changed).
2. `install.ps1` downloads the pinned **Python**, verifies its SHA-256 and unpacks it into `windows\tools\python\` with `tar.exe`.
3. Python then downloads, verifies and unpacks **CMake**, **Ninja** and **GCC + gdb** (in the order of `tools.tsv`) and writes a marker per tool. Running the installer again does nothing for finished tools.

Nothing outside `windows\tools\` is touched.

### Clone of an existing project

```bat
git clone --recurse-submodules <project URL>
cd <project>
toolchain\windows\install.cmd
```

Without `--recurse-submodules`: `git submodule update --init toolchain` first.

**Long paths:** keep the project folder path short (for example `C:\dev\MyProject`) and, once, run `git config --global core.longpaths true`. The installer itself uses extended-length paths for unpacking.

## 3. What gets installed

| Folder in `windows\tools\` | Content | Size |
|---|---|---|
| `python\` | Python 3.14.11 (runs `ws`) | 158 MB |
| `cmake\` | CMake 4.5.2 | 169 MB |
| `ninja\` | Ninja 1.13.2 | < 1 MB |
| `gcc\` | GCC 15.2.0 (`gcc.exe`, `g++.exe`), 64-bit MinGW-w64 headers and libraries, binutils, `gdb.exe` | 751 MB |

This replaces any older 32-bit MinGW: the compiler targets `x86_64-w64-mingw32`.

## 4. Daily use

Run from the project root in Command Prompt:

```bat
ws.cmd new two_sum                   REM C++ unit  (source_code\two_sum\{inc,src})
ws.cmd new bubble_sort --lang c      REM C unit
ws.cmd build two_sum                 REM configure + build (Debug)
ws.cmd run two_sum -t release        REM build + run
ws.cmd run parser -- input.txt -v    REM arguments after -- go to your program
ws.cmd build --all
ws.cmd clean                         REM delete build\   (clean -t debug | release for one type)
ws.cmd list                          REM units
ws.cmd info                          REM tool versions in use
```

Executables are in `build\windows-debug\bin\<unit>\<unit>.exe` and `build\windows-release\bin\<unit>\<unit>.exe`. They are linked with `-static`, so they run without any DLLs from the toolchain. All commands, unit rules and `ws.json` are described in [../README.md](../README.md).

Optional: to use the bundled tools by hand in a Command Prompt window:

```bat
set PATH=%CD%\toolchain\windows\tools\gcc\bin;%CD%\toolchain\windows\tools\cmake\bin;%CD%\toolchain\windows\tools\ninja;%PATH%
```

## 5. VS Code

1. Install the recommended extensions when VS Code offers them: **C/C++** and **CMake Tools**.
2. Open **`<project>_windows.code-workspace`** (File > Open Workspace from File). It points CMake Tools at the bundled `cmake.exe`, sets the terminal `PATH` and makes Command Prompt the default terminal.
3. Choose the configure preset `windows-debug` or `windows-release` in the status bar.
4. **Terminal > Run Task**: *New unit*, *Build unit* (also `Ctrl+Shift+B`), *Run unit*, *Clean build*.
5. Debug: select the unit as launch target in the CMake Tools status bar, then F5 (**Debug selected CMake target**). It uses the bundled `gdb.exe`. Use a Debug build.

## 6. Update

Optional, see also the main README:

```bat
windows\check_updates.cmd        REM lists tools with a newer release (exit code 10 = updates available)
windows\update.cmd               REM moves the pins (Windows and Linux manifests) and installs
windows\update.cmd gcc cmake     REM only these tools
```

If `update.cmd` reports that **Python** was updated: delete `windows\tools\python` and run `windows\install.cmd` once (the running Python cannot replace itself).

Other maintenance commands (they run after the Python bootstrap): `windows\install.cmd list`, `windows\install.cmd pin <tool>`, `windows\install.cmd sync --force` (reinstall everything).

To remove everything that was downloaded: `rmdir /s /q toolchain\windows\tools`.

## 7. Notes

- **Antivirus / Defender:** unpacking GCC creates about 5,000 files and can be slow while real-time scanning is on. If your policy allows, exclude `toolchain\windows\tools` from scanning.
- **Proxy:** the Python download uses PowerShell, which follows the Windows proxy settings. The later downloads use Python, which reads `HTTPS_PROXY` / `HTTP_PROXY`: `set HTTPS_PROXY=http://host:port`.
- **Line endings:** `.cmd` and `.ps1` files must have CRLF; `.gitattributes` enforces it. Do not convert them to LF.
- **WSL / Git Bash:** `ws.cmd` and the Windows tools are for the Windows side. For a Linux build inside WSL use the Linux instructions in a Linux checkout.

## 8. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `tar.exe not found` | Windows 10 older than version 1803. Update Windows, or unpack the Python archive by hand into `windows\tools\python` (strip the top folder) and run the installer again. |
| `running scripts is disabled on this system` | You ran `install.ps1` directly. Use `install.cmd`, which bypasses the policy for that process. |
| `checksum mismatch for the Python download` | Corrupted download or changed upstream file. Run again; if it persists, do not use it. |
| Download fails or hangs | Proxy/firewall. See the proxy note above; or download the archives by hand into `windows\tools\.cache\` under the file names given in `tools.tsv` (hash-checked, reused). |
| `Toolchain not installed. Run: toolchain\windows\install.cmd` | The tools were not downloaded in this clone. Run the installer. |
| `'ws.cmd' is not recognized` in PowerShell | Use `.\ws.cmd`, or Command Prompt. |
| `Filename too long` during `git clone` | `git config --global core.longpaths true` and use a shorter folder. |
| Windows build fails on a feature GCC 15 lacks | Check the C++ standard in `ws.json`; the library supports what GCC 15 supports (C++23 is mostly complete, C++26 experimental). |
| VS Code: CMake Tools finds no presets or the wrong CMake | Open `<project>_windows.code-workspace`, not just the folder. |
