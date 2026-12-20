@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
node "%~dp0film\mix.cjs" "%~1"
pause
