@echo off
rem v4 egitim kuyrugu: kaldigi adimdan devam eder (indirmeler, kontrol, egitim, secim).
rem Bilgisayar acilinca Baslangic klasorundeki kisayolla otomatik calisir; kuyruk bitince kisayol silinir.
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
echo v4 egitim kuyrugu calisiyor. Bu pencereyi KAPATMAYIN (kapatirsaniz bir sonraki acilista kaldigi yerden surer).
echo Ilerleme: results\v4\kuyruk.log
"%~dp0.venv\Scripts\python.exe" -X utf8 -m src.v4_kuyruk
echo.
echo Kuyruk durdu (cikis kodu %errorlevel%). Ayrinti: results\v4\kuyruk.log
pause
