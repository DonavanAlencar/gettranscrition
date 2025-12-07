@echo off
REM Script para instalar todas as dependências do projeto
REM Funciona no Prompt de Comando e PowerShell

if not exist .venv (
    echo Ambiente .venv nao encontrado. Execute "python -m venv .venv" primeiro.
    exit /b 1
)

echo Ativando ambiente virtual...
call .venv\Scripts\activate.bat

echo Atualizando pip...
python -m pip install --upgrade pip

echo Instalando PySimpleGUI (requer indice extra)...
python -m pip install --extra-index-url https://PySimpleGUI.net/install PySimpleGUI

echo Instalando demais dependencias...
python -m pip install -r requirements.txt

if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo Dependencias instaladas com sucesso!
    echo ========================================
    echo.
    echo Para executar a aplicacao, use:
    echo   python main.py
    echo.
) else (
    echo.
    echo Erro ao instalar dependencias. Verifique as mensagens acima.
    exit /b %errorlevel%
)

