@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo KASH STORE - vitrine
echo ============================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\launch_python_app.ps1" -Entry "src\main.py" -DisplayName "KASH STORE"
if errorlevel 1 (
  echo.
  echo Nao foi possivel abrir a KASH STORE pelo .bat.
  echo Veja a mensagem acima. Se pela IDE funciona, provavelmente o Python da IDE nao esta no PATH do Windows.
  echo.
  pause
  exit /b 1
)

echo.
echo O sistema foi fechado.
pause
