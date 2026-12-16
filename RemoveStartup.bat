@echo off
set "AIR_OS_FILE_NAME=AirOS - CircleMenu.lnk"

del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\%AIR_OS_FILE_NAME%"
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\%AIR_OS_FILE_NAME%"

echo AirOS - CircleMenu was removed from the Start Menu and Autostart folders.
PAUSE