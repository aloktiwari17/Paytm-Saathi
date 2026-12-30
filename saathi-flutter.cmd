@echo off
setlocal
set "FLUTTER_ROOT=%~dp0.tools\flutter"
set "PUB_CACHE=%~dp0.tools\pub-cache"
set "PATH=%FLUTTER_ROOT%\bin;%PATH%"
set "FLUTTER_SUPPRESS_ANALYTICS=true"
set "DART_SUPPRESS_ANALYTICS=true"
if not exist "%FLUTTER_ROOT%\bin\flutter.bat" (
  echo Flutter SDK missing from "%FLUTTER_ROOT%".
  exit /b 1
)
pushd "%~dp0frontend" || exit /b 1
call "%FLUTTER_ROOT%\bin\flutter.bat" %*
set "result=%errorlevel%"
popd
exit /b %result%
