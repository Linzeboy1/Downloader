@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
cd /d "%~dp0"
if not defined PY set PY=py
%PY% --version >nul 2>nul
if errorlevel 1 set PY=python
echo ==============================================
echo   Downloader-installer bouwen - enkele minuten
echo ==============================================
echo.
if not exist youtube_downloader.py (
  echo youtube_downloader.py staat niet in dezelfde map als dit bestand.
  goto fout
)
if not exist installer.iss (
  echo installer.iss staat niet in dezelfde map als dit bestand.
  goto fout
)
set VER=
for /f "usebackq" %%V in (`%PY% -c "import re;print(re.search(r'APP_VERSION\s*=\s*.([0-9.]+).',open('youtube_downloader.py').read()).group(1))"`) do set VER=%%V
if "!VER!"=="" (
  echo Kon het versienummer niet lezen uit youtube_downloader.py.
  goto fout
)
echo Versie: !VER!
echo.
set ICON=
if exist icon.ico set ICON=--icon "%~dp0icon.ico" --add-data "%~dp0icon.ico;."
if not exist icon.ico echo LET OP: icon.ico staat niet in deze map. Zonder dit bestand krijgt de app geen pictogram.
echo [1/4] Onderdelen installeren...
%PY% -m pip install -U pip pyinstaller "yt-dlp[default]" imageio-ffmpeg pillow
if errorlevel 1 goto fout
%PY% -m pip install -U spotdl
set EXTRA=
%PY% -c "import spotdl" >nul 2>nul
if not errorlevel 1 (
  set EXTRA=--collect-all spotdl --copy-metadata spotdl
  for %%M in (ytmusicapi pykakasi syncedlyrics spotipy) do (
    %PY% -c "import %%M" >nul 2>nul
    if not errorlevel 1 set EXTRA=!EXTRA! --collect-all %%M
  )
) else (
  echo Let op: spotDL kon niet worden geinstalleerd. De app werkt dan zonder Spotify.
)
echo.
echo Deno (JavaScript-runtime voor YouTube) ophalen...
if not exist deno.exe powershell -NoProfile -Command "try { $ProgressPreference='SilentlyContinue'; Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip' -OutFile 'deno.zip'; Expand-Archive -Force 'deno.zip' -DestinationPath '.'; Remove-Item 'deno.zip' } catch { Write-Host $_.Exception.Message; exit 1 }"
set DENO=
if exist deno.exe set DENO=--add-data "%~dp0deno.exe;."
if not exist deno.exe echo LET OP: deno kon niet worden opgehaald. De app werkt dan, maar sommige YouTube-formaten kunnen ontbreken.
set EJS=
%PY% -c "import yt_dlp_ejs" >nul 2>nul
if not errorlevel 1 set EJS=--collect-all yt_dlp_ejs
set CURL=
%PY% -c "import curl_cffi" >nul 2>nul
if not errorlevel 1 set CURL=--collect-all curl_cffi
echo.
echo [2/4] Programma bouwen...
%PY% -m PyInstaller --noconfirm --clean --onedir --noconsole --name Downloader !ICON! --collect-all yt_dlp --collect-all imageio_ffmpeg --hidden-import PIL._tkinter_finder !DENO! !EJS! !CURL! !EXTRA! youtube_downloader.py
if errorlevel 1 goto fout
echo.
echo [3/4] Inno Setup zoeken...
call :zoek_iscc
if "!ISCC!"=="" (
  echo Inno Setup is niet gevonden. Het wordt nu geinstalleerd via winget...
  winget install --id JRSoftware.InnoSetup -e --silent --accept-package-agreements --accept-source-agreements
  call :zoek_iscc
)
if "!ISCC!"=="" (
  echo Inno Setup kon niet worden gevonden of geinstalleerd.
  echo Installeer het zelf via https://jrsoftware.org/isdl.php en draai dit script opnieuw.
  goto fout
)
echo Gevonden: !ISCC!
echo.
echo [4/4] Installer maken...
echo Dit kan enkele minuten duren: de app wordt nu ingepakt. Hieronder zie je welke bestanden worden verwerkt.
"!ISCC!" /DAppVersion=!VER! installer.iss
if errorlevel 1 goto fout
copy /y "installer_output\Downloader-Setup.exe" "Downloader-Setup.exe" >nul
set HASH=
for /f "usebackq" %%H in (`powershell -NoProfile -Command "(Get-FileHash -Algorithm SHA256 'Downloader-Setup.exe').Hash.ToLower()"`) do set HASH=%%H
set SITEBASE=
if exist update.json del update.json
if exist website_url.txt set /p SITEBASE=<website_url.txt
if not "!SITEBASE!"=="" %PY% youtube_downloader.py --make-manifest !VER! !HASH! "!SITEBASE!"
echo.
echo ==============================================
echo   Klaar!
echo ==============================================
echo Installer: %~dp0Downloader-Setup.exe
echo.
echo Dubbelklik daarop om Downloader te installeren (bureaublad, startmenu en verwijderen via Instellingen).
echo.
echo Een update uitbrengen? Maak op GitHub een release met tag v!VER! en upload Downloader-Setup.exe.
echo Zet dit in de beschrijving van de release, dan controleert de app de download:
echo   sha256: !HASH!
echo.
if exist update.json echo Eigen website: upload Downloader-Setup.exe en update.json naar !SITEBASE!
if exist update.json echo.
if not defined CI pause
exit /b 0

:zoek_iscc
set ISCC=
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe
exit /b 0

:fout
echo.
echo Er ging iets mis. Maak een screenshot van dit venster en stuur het naar mij.
if not defined CI pause
exit /b 1
