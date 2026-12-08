@echo off
REM ===========================================================================
REM  ArbBot - release
REM  bump src\__init__.py -> tests -> PyInstaller EXE -> commit + push
REM
REM  Usage:  release.bat [--yes] [--build-only] [--check]
REM  The CI files in .github\workflows are git-ignored (the gh token has no
REM  workflow scope), so this script pushes source + installer build, nothing else.
REM ===========================================================================
setlocal EnableExtensions
pushd "%~dp0" >nul
title ArbBot - release
set "NAME=ArbBot"
set "BRANCH=main"
set "PY=.venv\Scripts\python.exe"
set "YES=0"
set "BUILDONLY=0"
set "PUBLISH=1"
set "CHECK=0"
if "%~1"=="" goto :args_done
:args
if /i "%~1"=="--yes"        set "YES=1"
if /i "%~1"=="-y"           set "YES=1"
if /i "%~1"=="--build-only" set "BUILDONLY=1"
if /i "%~1"=="--no-publish" set "PUBLISH=0"
if /i "%~1"=="--check"      set "CHECK=1"
if /i "%~1"=="--help"       goto :help
shift
if not "%~1"=="" goto :args
:args_done

for /f "usebackq delims=" %%v in (`node -p "require('fs').readFileSync('src/__init__.py','utf8').match(/__version__\s*=\s*[\x27\x22]([^\x27\x22]+)/)[1]" 2^>nul`) do set "VER=%%v"
if not defined VER set "VER=(unknown)"

echo ===============================================================
echo   %NAME%  -  release
echo ===============================================================
echo   version: %VER% (src\__init__.py)
echo   branch : %BRANCH%
echo.

where node >nul 2>nul || goto :no_node
where git  >nul 2>nul || goto :no_git
if "%PUBLISH%"=="1" (
  where gh >nul 2>nul || goto :no_gh
  gh auth status >nul 2>nul || goto :no_gh_auth
)
if not exist "%PY%" goto :no_venv
if not exist "scripts\build_exe.py" goto :no_build

if "%CHECK%"=="1" (
  echo [check] %PY% present
  echo [check] scripts\build_exe.py present
  echo [check] outputs: dist\ArbBot\ from PyInstaller
  echo [check] nothing was bumped, built or pushed.
  goto :built
)

if "%BUILDONLY%"=="1" goto :no_bump
node -e "const fs=require('fs');const p='src/__init__.py';const s=fs.readFileSync(p,'utf8');const m=s.match(/__version__\s*=\s*['\"]([0-9]+\.[0-9]+\.[0-9]+)['\"]/);if(!m){console.error('no __version__ x.y.z found');process.exit(1)}const parts=m[1].split('.').map(Number);parts[2]+=1;const next=parts.join('.');fs.writeFileSync(p,s.replace(m[0],'__version__ = \"'+next+'\"'));console.log(next);"
if errorlevel 1 goto :fail
for /f "usebackq delims=" %%v in (`node -p "require('fs').readFileSync('src/__init__.py','utf8').match(/__version__\s*=\s*[\x27\x22]([^\x27\x22]+)/)[1]"`) do set "VER=%%v"
echo      bumped to %VER%
:no_bump

echo.
echo [1/3] tests
call "%PY%" -m pytest tests
if errorlevel 1 goto :fail

echo.
echo [2/3] PyInstaller EXE
call "%PY%" scripts\build_exe.py
if errorlevel 1 goto :fail

if "%BUILDONLY%"=="1" goto :built

echo.
echo [3/3] commit + push
git rev-parse --is-inside-work-tree >nul 2>nul || goto :no_repo
git status --short
git status --porcelain | findstr /I /C:"/data/" /C:"ud-" /C:"opera-profile" /C:".env" /C:"/dist/" /C:"/build/" >nul 2>nul
if not errorlevel 1 goto :secret_guard
if "%YES%"=="1" goto :do_push
echo.
set /p OK="Commit and push to origin %BRANCH%? [y/N] "
if /i not "%OK%"=="y" goto :built
:do_push
git add -A
git commit -m "chore(release): %VER%"
if errorlevel 1 echo      (nothing to commit - pushing the current tree)
git push origin %BRANCH%
if errorlevel 1 goto :fail

REM ---- GitHub release (build artifacts) -------------------------------------
if "%PUBLISH%"=="0" (
  echo     skipped GitHub release. Run:  gh release create v%VER% --target %BRANCH% --generate-notes
  goto :built
)
echo.
echo     GitHub release v%VER% - uploading build artifacts
gh release view "v%VER%" >nul 2>nul || gh release create "v%VER%" --target %BRANCH% --title "%NAME% %VER%" --generate-notes
if errorlevel 1 goto :fail
REM PyInstaller writes dist\ArbBot.exe for a one-file build and dist\ArbBot\ for a
REM one-folder build; attach whichever this run produced.
if exist "dist\ArbBot.exe" (
  echo        uploading ArbBot-%VER%-win.exe
  gh release upload "v%VER%" "dist\ArbBot.exe#ArbBot-%VER%-win.exe" --clobber
  if errorlevel 1 goto :fail
)
if exist "dist\ArbBot" (
  powershell -NoProfile -Command "Compress-Archive -Path 'dist\ArbBot\*' -DestinationPath 'dist\ArbBot-%VER%-win.zip' -Force"
  if errorlevel 1 goto :fail
  echo        uploading ArbBot-%VER%-win.zip
  gh release upload "v%VER%" "dist\ArbBot-%VER%-win.zip" --clobber
  if errorlevel 1 goto :fail
)
echo      release: https://github.com/Richardnajem/arbbot/releases/tag/v%VER%

:built
echo.
echo ===============================================================
echo   DONE - %NAME% %VER%
if "%BUILDONLY%"=="1" echo   (build only: nothing was committed or pushed)
echo ===============================================================
popd >nul
if "%CHECK%"=="1" exit /b 0
if "%YES%"=="1" exit /b 0
pause
exit /b 0

:help
echo Usage: release.bat [--yes] [--build-only] [--check]
popd >nul
exit /b 0
:no_node
echo [x] Node.js is not on PATH (used only to read/bump the version).
goto :fail
:no_git
echo [x] git is not on PATH.
goto :fail
:no_venv
echo [x] %PY% is missing - create the venv first.
goto :fail
:no_build
echo [x] scripts\build_exe.py is missing.
goto :fail
:no_repo
echo [x] This folder is not a git repository - cannot push.
goto :fail
:secret_guard
echo [x] Refusing to commit: an .env, a browser profile or a build folder is staged.
goto :fail
:no_gh
echo [x] gh (GitHub CLI) is not on PATH - install it, or run with --no-publish.
goto :fail
:no_gh_auth
echo [x] gh is not signed in - run:  gh auth login   (or run with --no-publish)
goto :fail
:fail
echo.
echo [x] RELEASE STOPPED. Fix the error above and re-run.
popd >nul
if "%YES%"=="1" exit /b 1
pause
exit /b 1
