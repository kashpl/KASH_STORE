@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo KASH STORE - administracao
echo ============================================
echo.

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\launch_python_app.ps1" -Entry "src\admin.py" -DisplayName "KASH STORE Admin"
if errorlevel 1 (
  echo.
  echo Nao foi possivel abrir a administracao pelo .bat.
  echo Veja a mensagem acima. Se pela IDE funciona, provavelmente o Python da IDE nao esta no PATH do Windows.
  echo.
  pause
  exit /b 1
)

echo.
echo O sistema foi fechado.
pause
