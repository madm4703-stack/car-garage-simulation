@echo off
setlocal
title Car Garage Simulation
cd /d "%~dp0"

set "PY="
where python >nul 2>nul
if not errorlevel 1 set "PY=python"
if not defined PY (
  where py >nul 2>nul
  if not errorlevel 1 set "PY=py -3"
)
if not defined PY goto NOPYTHON

echo Python version:
%PY% --version
echo.

echo Preparing pip...
%PY% -m pip install --quiet --upgrade pip setuptools wheel

echo.
echo Installing the libraries (first time only, needs internet)...
%PY% -m pip install --only-binary=:all: pygame PyOpenGL
if errorlevel 1 (
  echo.
  echo The normal package did not have a ready build for your Python version.
  echo Trying the compatible build instead...
  %PY% -m pip install pygame-ce PyOpenGL
)

%PY% -c "import pygame, OpenGL" >nul 2>nul
if errorlevel 1 goto NOLIBS

echo.
echo Starting the simulation...
echo.
%PY% main.py
if errorlevel 1 goto RUNERROR
goto END

:NOPYTHON
echo.
echo Python was not found on this computer.
echo.
echo 1. Install Python 3.12 from https://www.python.org/downloads/
echo 2. During setup, tick "Add python.exe to PATH"
echo 3. Then run this file again.
echo.
pause
goto END

:NOLIBS
echo.
echo The libraries still could not be installed.
echo.
echo Easiest fix: install Python 3.12 from https://www.python.org/downloads/
echo (tick "Add python.exe to PATH"), then run this file again.
echo.
echo Or, in a command window in this folder:
echo    %PY% -m pip install pygame-ce PyOpenGL
echo.
pause
goto END

:RUNERROR
echo.
echo The simulation stopped with an error. Copy the text above and send it over.
echo.
pause

:END
endlocal
