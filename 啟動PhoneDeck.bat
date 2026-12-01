@echo off
chcp 65001 >nul
title Phone Deck
cd /d "%~dp0"

python --version >nul 2>&1
if errorlevel 1 (
  echo [錯誤] 找不到 Python，請先安裝 Python 並勾選 Add python.exe to PATH。
  echo 下載網址：https://www.python.org/downloads/
  pause
  exit /b 1
)

rem 第一次執行時自動安裝需要的套件
python -c "import pyautogui, qrcode, obsws_python" >nul 2>&1
if errorlevel 1 (
  echo 正在安裝必要套件，請稍候...
  python -m pip install -r requirements.txt
)

python server.py
pause
