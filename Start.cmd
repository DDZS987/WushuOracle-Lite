@echo off
setlocal
cd /d "%~dp0"
if not exist work\venv\Scripts\python.exe (
 echo Preparing Python environment...
 py -3.12 -m venv work\venv 2>nul || python -m venv work\venv || goto failed
)
set "PY=work\venv\Scripts\python.exe"
"%PY%" -c "import cv2,numpy,tkinter" >nul 2>&1 || "%PY%" -m pip install --only-binary=:all: -r outputs\requirements.txt || goto failed
"%PY%" -c "import cv2,numpy,tkinter" || goto failed
if not exist outputs\Observer.exe (
 if not exist Compile.cmd goto failed
 call Compile.cmd || goto failed
)
if /i "%~1"=="--check" exit /b 0
start "" /d "%~dp0outputs" "%~dp0outputs\Observer.exe"
exit /b 0
:failed
echo Setup failed. Install Python 3.12 x64 with pip and Tcl/Tk, then retry.
pause
exit /b 1
