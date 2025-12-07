@echo off
setlocal
if not exist .venv (
    echo Ambiente .venv nao encontrado. Execute "python -m venv .venv".
    exit /b 1
)

REM Ativa o ambiente virtual usando activate.bat (funciona no cmd e PowerShell)
call .venv\Scripts\activate.bat

REM Verifica se pyinstaller está instalado
where pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo PyInstaller nao encontrado. Instalando...
    pip install pyinstaller
    if %errorlevel% neq 0 (
        echo Falha ao instalar PyInstaller.
        exit /b %errorlevel%
    )
)

REM Executa o PyInstaller
pyinstaller --onefile --name yt_transcriber_gui --noconsole --add-data "icons;icons" main.py
if %errorlevel% neq 0 (
    echo Falha ao gerar executavel. Verifique os logs do PyInstaller.
    exit /b %errorlevel%
)
echo Executavel gerado em dist\yt_transcriber_gui.exe
endlocal
