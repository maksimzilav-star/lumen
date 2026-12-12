@echo off
cd /d "%~dp0"
where java >nul 2>nul || (echo Java not found. Install JDK 21 from adoptium.net & goto fail)
where py >nul 2>nul || (echo Python not found. Install it from python.org & goto fail)

if not exist tools\gradle-9.2.1\bin\gradle.bat (
    echo Downloading Gradle...
    if not exist tools mkdir tools
    curl -fL -o tools\gradle.zip https://services.gradle.org/distributions/gradle-9.2.1-bin.zip || goto fail
    tar -xf tools\gradle.zip -C tools || goto fail
)

echo Building the mod...
call tools\gradle-9.2.1\bin\gradle.bat build || goto fail
copy /y build\libs\lumen-0.1.0.jar launcher\lumen.jar >nul || goto fail

echo Building the launcher...
py -3 -m venv tools\venv || goto fail
tools\venv\Scripts\python -m pip install -r launcher\requirements.txt pyinstaller || goto fail
cd launcher
..\tools\venv\Scripts\pyinstaller --noconfirm --onefile --windowed --name Lumen --collect-data minecraft_launcher_lib --collect-data customtkinter --add-data "lumen.jar;." main.py || goto fail
copy /y dist\Lumen.exe ..\Lumen.exe >nul || goto fail

echo.
echo DONE: Lumen.exe is next to build.bat
pause
exit /b 0

:fail
echo.
echo BUILD FAILED. Send a screenshot of the error.
pause
exit /b 1
