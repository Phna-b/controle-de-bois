#define MyVersion GetEnv("APP_VERSION")
[Setup]
AppId=ControleDeBoisLocal
AppName=Controle de bois
AppVersion={#MyVersion}
DefaultDirName={localappdata}\BoviMax
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=release
OutputBaseFilename=controle-de-bois-setup
Compression=lzma2
SolidCompression=yes
AppMutex=ControleDeBoisLauncher
UninstallDisplayIcon={app}\runtime\ControleDeBois.exe
[Files]
Source: "dist\ControleDeBois\*"; DestDir: "{app}\runtime"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "index.html"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "assets\*"; DestDir: "{app}\app\assets"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "server.py"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "updater.py"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "local_settings.py"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "prepare.py"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "version.json"; DestDir: "{app}\app"; Flags: ignoreversion
Source: "vendor\*"; DestDir: "{app}\app\vendor"; Flags: ignoreversion recursesubdirs
[Icons]
Name: "{userdesktop}\Controle de bois"; Filename: "{app}\runtime\ControleDeBois.exe"; WorkingDir: "{app}\app"
Name: "{userprograms}\Controle de bois"; Filename: "{app}\runtime\ControleDeBois.exe"; WorkingDir: "{app}\app"
[Run]
Filename: "{app}\runtime\ControleDeBois.exe"; Description: "Abrir Controle de bois"; Flags: nowait postinstall skipifsilent
[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
