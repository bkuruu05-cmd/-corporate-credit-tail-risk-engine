@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo CBAM Risk Engine baslatiliyor...

set "PY_EXE="
if exist ".venv\Scripts\python.exe" set "PY_EXE=.venv\Scripts\python.exe"
if not defined PY_EXE if exist "%LocalAppData%\Programs\Python\Python314\python.exe" set "PY_EXE=%LocalAppData%\Programs\Python\Python314\python.exe"
if not defined PY_EXE if exist "%LocalAppData%\Programs\Python\Python313\python.exe" set "PY_EXE=%LocalAppData%\Programs\Python\Python313\python.exe"
if not defined PY_EXE if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set "PY_EXE=%LocalAppData%\Programs\Python\Python312\python.exe"
if not defined PY_EXE if exist "%LocalAppData%\Programs\Python\Python311\python.exe" set "PY_EXE=%LocalAppData%\Programs\Python\Python311\python.exe"

if not defined PY_EXE (
    python -c "import streamlit" >nul 2>&1
    if not errorlevel 1 set "PY_EXE=python"
)

if not defined PY_EXE (
    echo [HATA] Streamlit kurulu gecerli bir Python bulunamadi.
    echo Lutfen Python 3.11+ kurup "pip install -r requirements.txt" calistirin.
    pause
    exit /b 1
)

echo Kullanilan Python: %PY_EXE%
echo Tarayici otomatik acilmazsa: http://localhost:8501
"%PY_EXE%" -m streamlit run app.py --browser.gatherUsageStats false --server.port 8501
if errorlevel 1 (
    echo.
    echo [HATA] Uygulama beklenmedik sekilde kapandi.
    pause
)
