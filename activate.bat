@echo off
REM Script para ativar o ambiente virtual no Windows
REM Use este script se tiver problemas com a política de execução do PowerShell

if not exist .venv (
    echo Ambiente .venv nao encontrado. Execute "python -m venv .venv" primeiro.
    exit /b 1
)

call .venv\Scripts\activate.bat
echo Ambiente virtual ativado!
echo Para desativar, digite: deactivate

