@ECHO OFF
:: Launcher for ws.py on Windows. Uses the Python installed by toolchain\windows\install.cmd.
setlocal EnableExtensions

set "HERE=%~dp0"
for %%I in ("%HERE%..") do set "TC=%%~fI"
if not defined WS_REPO_ROOT for %%I in ("%TC%\..") do set "WS_REPO_ROOT=%%~fI"

set "PY=%TC%\windows\tools\python\python.exe"
if not exist "%PY%" (
    echo [ERROR] Toolchain not installed. Run: toolchain\windows\install.cmd
    exit /b 1
)

"%PY%" "%HERE%ws.py" %*
exit /b %ERRORLEVEL%
