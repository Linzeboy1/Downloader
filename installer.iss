; Inno Setup-script voor Downloader.
; Wordt gebruikt door build_installer.bat (je hoeft dit bestand niet zelf te openen).

#ifndef AppVersion
  #define AppVersion "2.1"
#endif

[Setup]
; Vaste ID: zo herkent Windows een nieuwe versie als update van dezelfde app.
AppId={{B7C1F2A4-5D3E-4A8B-9E21-6F0C4D7A1E35}
AppName=Downloader
AppVersion={#AppVersion}
AppVerName=Downloader {#AppVersion}
AppPublisher=Downloader
DefaultDirName={autopf}\Downloader
DefaultGroupName=Downloader
DisableProgramGroupPage=yes
; Installeren voor de huidige gebruiker: geen beheerdersrechten nodig, updates gaan zonder UAC-melding.
PrivilegesRequired=lowest
OutputDir=installer_output
OutputBaseFilename=Downloader-Setup
UninstallDisplayIcon={app}\Downloader.exe
; Sneller comprimeren: de installer wordt iets groter, maar het bouwen duurt veel korter.
Compression=lzma2/fast
LZMANumBlockThreads=4
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
#if FileExists("icon.ico")
SetupIconFile=icon.ico
#endif

[Languages]
Name: "dutch"; MessagesFile: "compiler:Languages\Dutch.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
; Extra talen: alleen toegevoegd als Inno Setup ze meelevert, zodat het bouwen nooit hierop vastloopt.
#if FileExists(CompilerPath + "Languages\German.isl")
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
#endif
#if FileExists(CompilerPath + "Languages\French.isl")
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
#endif
#if FileExists(CompilerPath + "Languages\Spanish.isl")
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
#endif

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\Downloader\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
#if FileExists("icon.ico")
Source: "icon.ico"; DestDir: "{app}"; Flags: ignoreversion
#endif

[Icons]
Name: "{autoprograms}\Downloader"; Filename: "{app}\Downloader.exe"
Name: "{autodesktop}\Downloader"; Filename: "{app}\Downloader.exe"; Tasks: desktopicon

[Run]
; Normale installatie: vraag of de app gestart moet worden.
Filename: "{app}\Downloader.exe"; Description: "{cm:LaunchProgram,Downloader}"; Flags: nowait postinstall skipifsilent
; Stille installatie (= update vanuit de app): start de app meteen weer.
Filename: "{app}\Downloader.exe"; Flags: nowait; Check: WizardSilent
