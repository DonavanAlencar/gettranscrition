@echo off
REM ========================================
REM Script Principal - Executa a Aplicacao
REM ========================================

REM Verifica se o ambiente virtual existe
if not exist .venv (
    echo.
    echo [AVISO] Ambiente virtual nao encontrado!
    echo.
    echo Execute primeiro: setup.bat
    echo.
    pause
    exit /b 1
)

REM Verifica se as dependencias estao instaladas
.venv\Scripts\python.exe -c "import PySimpleGUI" >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [AVISO] Dependencias nao instaladas!
    echo.
    echo Execute primeiro: setup.bat
    echo.
    pause
    exit /b 1
)

REM Executa a aplicacao
echo.
echo Iniciando aplicacao...
echo.
.venv\Scripts\python.exe main.py

