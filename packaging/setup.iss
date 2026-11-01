#ifndef AppVersion
#define AppVersion "4.3.1"
#endif
[Setup]
ShowLanguageDialog=yes
UsePreviousLanguage=yes
AppId=PlaylistStudio.Desktop
AppName=PlaylistStudio
AppVersion={#AppVersion}
AppPublisher=mburakharput
DefaultDirName={autopf}\PlaylistStudio
PrivilegesRequired=admin
UsePreviousAppDir=no
DisableDirPage=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
OutputDir=..\release
OutputBaseFilename=PlaylistStudio-{#AppVersion}-Setup-x64
SetupIconFile=..\assets\playlist-studio.ico
UninstallDisplayIcon={app}\PlaylistStudio.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=no
RestartApplications=no
[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
turkish.DesktopShortcut=Masaüstü kısayolu oluştur
english.DesktopShortcut=Create a desktop shortcut

[Files]
Source: "..\dist\PlaylistStudio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopShortcut}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Icons]
Name: "{autodesktop}\PlaylistStudio"; Filename: "{app}\PlaylistStudio.exe"; Tasks: desktopicon
Name: "{autoprograms}\PlaylistStudio"; Filename: "{app}\PlaylistStudio.exe"
[Run]
Filename: "{app}\PlaylistStudio.exe"; Description: "{cm:LaunchProgram,PlaylistStudio}"; Flags: nowait postinstall skipifsilent runasoriginaluser
