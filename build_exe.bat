@echo off
chcp 65001 >nul
setlocal

echo ============================================
echo    ArchStruct 3D - сборка автономного EXE
echo ============================================
echo.

REM Проверяем наличие Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ОШИБКА] Python не найден в PATH.
    echo Установите Python 3.9+ и повторите запуск.
    pause
    exit /b 1
)

echo [1/3] Установка зависимостей...
python -m pip install --upgrade pip
python -m pip install customtkinter pillow pyinstaller
if errorlevel 1 (
    echo [ОШИБКА] Не удалось установить зависимости.
    pause
    exit /b 1
)

echo.
echo [2/3] Сборка одного автономного файла...
python -m PyInstaller --noconsole --onefile --name "ArchStruct_3D" ^
    --collect-all customtkinter ^
    main.py
if errorlevel 1 (
    echo [ОШИБКА] Сборка не удалась.
    pause
    exit /b 1
)

echo.
echo [3/3] Готово!
echo Исполняемый файл: dist\ArchStruct_3D.exe
echo Его можно перенести на любой компьютер Windows без установленного Python.
echo.
pause
endlocal
