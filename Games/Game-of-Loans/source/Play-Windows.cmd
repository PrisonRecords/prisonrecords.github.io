@echo off
setlocal
cd /d "%~dp0"
set "loan_edge=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not exist "%loan_edge%" set "loan_edge=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if exist "%loan_edge%" (
    start "" "%loan_edge%" "--app=file:///%~dp0index.html"
) else (
    start "" "index.html"
)
