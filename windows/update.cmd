@ECHO OFF
:: Optional: move the pins to the latest releases (all tools, or the ones named) and install them.
::   update.cmd            update everything that has a newer release
::   update.cmd gcc cmake  update only these
:: Updates windows\tools.tsv AND linux\tools.tsv; commit both inside the toolchain repo afterwards.
call "%~dp0install.cmd" update %*
exit /b %ERRORLEVEL%
