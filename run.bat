@echo off
REM Script para executar a aplicação usando o Python do ambiente virtual
REM Funciona no Prompt de Comando e PowerShell

if not exist .venv (
    echo Ambiente .venv nao encontrado. Execute "python -m venv .venv" primeiro.
    exit /b 1
)

echo Executando aplicacao...
.venv\Scripts\python.exe main.py

