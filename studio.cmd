@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set "BLENDER_USER_RESOURCES=%CD%\output\bpy-profile"
set "BLENDER_USER_EXTENSIONS=%CD%\output\bpy-profile\extensions"
"output\film\py311\python.exe" -X utf8 -B pipeline\studio.py %*
set "rc=%errorlevel%"
if "%~1"=="" pause
exit /b %rc%
