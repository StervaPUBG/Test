@echo off
chcp 65001 >nul
echo === Установка зависимостей ===
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pyinstaller

echo.
echo === Сборка одного exe-файла ===
python -m PyInstaller --onefile --windowed --name CodeGenerator code_generator.py

echo.
echo Готово! Файл CodeGenerator.exe находится в папке dist
pause
