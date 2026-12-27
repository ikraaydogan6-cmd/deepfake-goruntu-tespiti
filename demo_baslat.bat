@echo off
rem Deepfake Goruntu Tespiti demosunu baslatir (Activate.ps1 gerekmez).
chcp 65001 >nul
cd /d "%~dp0"
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo HATA: Sanal ortam bulunamadi: "%PY%"
  echo Proje klasorunde .venv olusturulmus olmali.
  pause
  exit /b 1
)
set PYTHONIOENCODING=utf-8
set GRADIO_ANALYTICS_ENABLED=False
rem Model agirliklari onbellekte; internet gerekmez
set HF_HUB_OFFLINE=1
echo Demo baslatiliyor. Model yukleniyor, bu bir dakika kadar surebilir.
echo Hazir olunca tarayici kendiliginden acilir: http://127.0.0.1:7860
echo Kapatmak icin bu pencereyi kapatin.
echo.
"%PY%" app\app.py --tarayici
echo.
echo Demo kapandi (cikis kodu %errorlevel%). Hata varsa yukarida gorunur.
pause
