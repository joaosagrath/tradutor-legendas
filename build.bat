@echo off
setlocal ENABLEDELAYEDEXPANSION

rem ===== Configuração =====
set ENTRY=app.py
set NAME_DEV=tradutor_dev
set NAME_PROD=tradutor
set PYI=python -m PyInstaller
set DATA_TEMPLATES=templates
set DATA_STATIC=static

rem ===== Verificações rápidas =====
if not exist "%ENTRY%" (
  echo [ERRO] Nao encontrei %ENTRY% na pasta atual.
  exit /b 1
)
if not exist "%DATA_TEMPLATES%" (
  echo [ERRO] Nao encontrei a pasta "%DATA_TEMPLATES%".
  exit /b 1
)

rem Monta --add-data dinamicamente (Windows usa ;)
set ADDDATA=--add-data "%DATA_TEMPLATES%;templates"
if exist "%DATA_STATIC%" (
  set ADDDATA=!ADDDATA! --add-data "%DATA_STATIC%;static"
)

rem Icone opcional
if exist "icon.ico" (
  set ICON=--icon "icon.ico"
) else (
  set ICON=
)

rem ===== Uso / roteamento =====
if /I "%~1"=="dev"  goto build_dev
if /I "%~1"=="prod" goto build_prod

echo.
echo Uso:
echo    build.bat dev    ^<-- build com console (desenvolvimento)
echo    build.bat prod   ^<-- build sem console (distribuicao)
echo.
exit /b 0


:clean
echo Limpando build anteriores...
rmdir /s /q build  2>nul
rmdir /s /q dist   2>nul
del /q "%NAME_DEV%.spec"  2>nul
del /q "%NAME_PROD%.spec" 2>nul
goto :eof


:build_dev
call :clean
echo.
echo ===== Build DEV (com console) =====
%PYI% ^
  --onefile ^
  --noconfirm ^
  %ADDDATA% ^
  %ICON% ^
  --hidden-import deep_translator ^
  --hidden-import deepl ^
  --hidden-import dotenv ^
  --name "%NAME_DEV%" ^
  "%ENTRY%"
call :post_copy "%NAME_DEV%"
goto :eof


:build_prod
call :clean
echo.
echo ===== Build PROD (sem console) =====
%PYI% ^
  --onefile ^
  --windowed ^
  --noconfirm ^
  %ADDDATA% ^
  %ICON% ^
  --hidden-import deep_translator ^
  --hidden-import deepl ^
  --hidden-import dotenv ^
  --name "%NAME_PROD%" ^
  "%ENTRY%"
call :post_copy "%NAME_PROD%"
goto :eof


:post_copy
set EXE_NAME=%~1
echo.
echo Copiando arquivos portateis para dist\ ...
if exist ".env" (
  copy /Y ".env" "dist\" >nul
)
if exist "engine_config.json" (
  copy /Y "engine_config.json" "dist\" >nul
)
echo.
echo ==== PRONTO! ====
echo Executavel: dist\%EXE_NAME%.exe
echo (Se for usar DeepL, coloque o .env ao lado do .exe)
echo.
pause
goto :eof
