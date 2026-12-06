; Inno Setup 6 script. Run after build.bat:  iscc build_windows\installer.iss
[Setup]
AppName=IntentIQ
AppVersion=0.1.0
AppPublisher=IntentIQ
DefaultDirName={autopf}\IntentIQ
DefaultGroupName=IntentIQ
OutputDir=..\dist
OutputBaseFilename=IntentIQ-Setup
SetupIconFile=intentiq.ico
UninstallDisplayIcon={app}\IntentIQ.exe
ArchitecturesInstallIn64BitMode=x64compatible
Compression=lzma2
SolidCompression=yes
[Files]
Source: "..\dist\IntentIQ\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{group}\IntentIQ"; Filename: "{app}\IntentIQ.exe"
Name: "{autodesktop}\IntentIQ"; Filename: "{app}\IntentIQ.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"
[Run]
Filename: "{app}\IntentIQ.exe"; Description: "Launch IntentIQ"; Flags: nowait postinstall skipifsilent
