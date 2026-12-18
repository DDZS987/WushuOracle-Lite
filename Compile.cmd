@echo off
setlocal
pushd "%~dp0outputs"
call build.cmd
if errorlevel 1 goto failed
move /y Observer.next.exe Observer.exe >nul || goto failed
popd
exit /b 0
:failed
popd
exit /b 1
