@ECHO OFF
:: Optional: show which pinned tools have a newer release. Exit code 10 means "updates available".
call "%~dp0install.cmd" check
exit /b %ERRORLEVEL%
