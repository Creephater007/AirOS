@echo off
set "AIR_OS_FILE_NAME=AirOS - CircleMenu.lnk"
set "AIR_OS_TARGET=%~dp0Start.bat"
set "AIR_OS_ICON=%~dp0favicon.ico"

powershell -NoProfile -Command "$ErrorActionPreference = 'Stop'; try { $target = $env:AIR_OS_TARGET; if (-not (Test-Path -LiteralPath $target)) { throw ('Start script not found: ' + $target) }; $ws = New-Object -ComObject WScript.Shell; $folders = @($ws.SpecialFolders('Programs'), $ws.SpecialFolders('Startup')); foreach ($folder in $folders) { $shortcut = $ws.CreateShortcut((Join-Path $folder $env:AIR_OS_FILE_NAME)); $shortcut.TargetPath = $target; $shortcut.WorkingDirectory = Split-Path -Parent $target; $shortcut.IconLocation = $env:AIR_OS_ICON; $shortcut.Save() } } catch { Write-Error $_; exit 1 }"

if errorlevel 1 (
	echo ERROR: The shortcuts could not be created.
) else (
	echo AirOS - CircleMenu was added to the Start Menu and Autostart folders.
)
PAUSE