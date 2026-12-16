@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PY=python"
if exist "%USERPROFILE%\AppData\Local\Programs\Python\Python314\python.exe" set "PY=%USERPROFILE%\AppData\Local\Programs\Python\Python314\python.exe"
if exist "%ProgramFiles%\Java\jdk-26\bin\javac.exe" set "PATH=%ProgramFiles%\Java\jdk-26\bin;%PATH%"
"%PY%" run.py
if errorlevel 1 goto failed
"%PY%" -m unittest discover -s tests -v
if errorlevel 1 goto failed
echo See build\studio.db and build\python.csv
if not "%~1"=="--no-pause" pause
exit /b 0
:failed
if not "%~1"=="--no-pause" pause
exit /b 1
