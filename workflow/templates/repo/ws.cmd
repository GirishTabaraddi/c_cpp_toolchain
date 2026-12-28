@ECHO OFF
call "%~dp0toolchain\workflow\ws.cmd" %*
exit /b %ERRORLEVEL%
