@echo off
REM ========================================
REM Script de Configuracao Completa
REM Configura tudo automaticamente: ambiente virtual e dependencias
REM ========================================
setlocal enabledelayedexpansion

echo.
echo ========================================
echo   CONFIGURACAO DO YT_TRANSCRIBER_GUI
echo ========================================
echo.

REM Verifica se Python esta instalado
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERRO] Python nao encontrado!
    echo Por favor, instale o Python 3.10 ou superior de:
    echo https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

echo [OK] Python encontrado
python --version

REM Cria ambiente virtual se nao existir
if not exist .venv (
    echo.
    echo [1/3] Criando ambiente virtual...
    python -m venv .venv
    if %errorlevel% neq 0 (
        echo [ERRO] Falha ao criar ambiente virtual.
        pause
        exit /b 1
    )
    echo [OK] Ambiente virtual criado!
) else (
    echo.
    echo [1/3] Ambiente virtual ja existe, pulando criacao...
)

REM Ativa ambiente virtual
echo.
echo [2/3] Ativando ambiente virtual...
call .venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo [ERRO] Falha ao ativar ambiente virtual.
    pause
    exit /b 1
)

REM Atualiza pip
echo.
echo [3/3] Instalando dependencias...
echo Atualizando pip...
python -m pip install --upgrade pip --quiet

REM Instala PySimpleGUI com indice extra
echo Instalando PySimpleGUI...
python -m pip install --extra-index-url https://PySimpleGUI.net/install PySimpleGUI --quiet
if %errorlevel% neq 0 (
    echo [AVISO] Falha ao instalar PySimpleGUI, tentando continuar...
)

REM Instala demais dependencias
echo Instalando demais dependencias (isso pode demorar alguns minutos)...
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo.
    echo [ERRO] Falha ao instalar dependencias.
    echo Verifique as mensagens acima para mais detalhes.
    pause
    exit /b %errorlevel%
)

echo.
echo ========================================
echo   CONFIGURACAO CONCLUIDA COM SUCESSO!
echo ========================================
echo.
echo Para executar a aplicacao, use:
echo   run.bat
echo.
echo Ou execute diretamente:
echo   .venv\Scripts\python.exe main.py
echo.
echo Para gerar o executavel, use:
echo   build_windows.bat
echo.
pause

