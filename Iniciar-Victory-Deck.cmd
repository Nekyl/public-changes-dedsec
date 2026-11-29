@echo off
setlocal
set "ROOT=%~dp0"
set "APP=%ROOT%launcher\app.py"
set "REQ=%ROOT%launcher\requirements.txt"

where python >nul 2>&1
if errorlevel 1 (
    echo [ERRO] Python 3 nao encontrado no PATH.
    echo Instale Python 3.11+ em https://www.python.org/downloads/ marcando "Add python.exe to PATH".
    pause
    exit /b 1
)

python -c "import PIL, win32gui" >nul 2>&1
if errorlevel 1 (
    echo Instalando dependencias Python do VIctory Engine Deck ^(Pillow + pywin32^)...
    python -m pip install --upgrade -r "%REQ%"
    if errorlevel 1 (
        echo [ERRO] Falha ao instalar dependencias Python.
        pause
        exit /b 1
    )
)

where pythonw >nul 2>&1
if %errorlevel%==0 (
    start "" pythonw "%APP%"
) else (
    start "" python "%APP%"
)
