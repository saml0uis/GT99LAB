@echo off
setlocal
title GT99LAB Event Studio
cd /d "%~dp0Programs" || exit /b 1
if not exist "python\python.exe" (
 echo Missing bundled Python. Extract the complete GT99LAB archive.
 pause
 exit /b 1
)
"python\python.exe" -I -B "studio\main.py"  %*
if errorlevel 1 (
 if "%~1"=="" pause
 exit /b 1
)

