@echo off
setlocal
pushd "%~dp0" || exit /b 1
wsl.exe -d Ubuntu -- bash presentation.sh resume
set "result=%ERRORLEVEL%"
popd
if not "%result%"=="0" if not "%result%"=="130" pause
exit /b %result%
