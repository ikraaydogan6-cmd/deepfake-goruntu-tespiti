@echo off
rem v5 egitim kuyrugu: kaldigi adimdan devam eder (indirmeler, veri dondurma 8 Aralik 14:00, kontrol, egitim, secim).
rem Bilgisayar acilinca Baslangic klasorundeki kisayolla otomatik calisir; kuyruk bitince kisayol silinir.
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
echo v5 egitim kuyrugu calisiyor. Bu pencereyi KAPATMAYIN (kapatirsaniz bir sonraki acilista kaldigi yerden surer).
echo Ilerleme: results\v5\kuyruk_v5.log   Sicaklik: results\v5\sicaklik.csv
"%~dp0.venv\Scripts\python.exe" -X utf8 -m src.v5_kuyruk
echo.
echo Kuyruk durdu (cikis kodu %errorlevel%). Ayrinti: results\v5\kuyruk_v5.log
pause
