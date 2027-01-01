@echo off
rem Drag one or more videos onto this file.
if "%~1"=="" (
  echo Drag a video onto this file.
  goto end
)
:next
py -m reelready "%~1"
shift
if not "%~1"=="" goto next
:end
pause
