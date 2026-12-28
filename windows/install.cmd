@ECHO OFF
:: Installs the Windows toolchain into windows\tools\ (git-ignored).
::   install.cmd            install everything listed in tools.tsv (default)
::   install.cmd <command>  run any "ws tools" command after the bootstrap: list, check, update, pin, sync --force
:: This shim only starts install.ps1 with a process-local execution policy, so no system setting is changed.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
exit /b %ERRORLEVEL%
