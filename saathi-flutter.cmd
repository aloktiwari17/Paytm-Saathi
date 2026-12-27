@echo off
setlocal
if exist "%~dp0.tools\flutter\bin\flutter.bat" set "FLUTTER_ROOT=%~dp0.tools\flutter"
if not defined PUB_CACHE set "PUB_CACHE=%~dp0.tools\pub-cache"
set "FLUTTER_SUPPRESS_ANALYTICS=true"
set "DART_SUPPRESS_ANALYTICS=true"
set "SAATHI_FLUTTER=flutter.bat"
if exist "%FLUTTER_ROOT%\bin\flutter.bat" set "SAATHI_FLUTTER=%FLUTTER_ROOT%\bin\flutter.bat"
pushd "%~dp0frontend" || exit /b 1
call "%SAATHI_FLUTTER%" %*
set "result=%errorlevel%"
popd
exit /b %result%
