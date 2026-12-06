@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul && (py -3 start-studio.py %* & goto done)
where python >nul 2>nul && (python start-studio.py %* & goto done)
echo The studio launcher uses Python 3. To play without it, open index.html.
echo Para jugar sin Python, abre index.html.
:done
pause
