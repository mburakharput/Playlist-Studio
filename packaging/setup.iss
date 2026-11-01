#ifndef AppVersion
#define AppVersion "4.3.4"
#endif
[Setup]
AppId=PlaylistStudio.Desktop
AppName=Playlist Studio
UninstallDisplayName=Playlist Studio
AppVersion={#AppVersion}
AppPublisher=mburakharput
VersionInfoCompany=mburakharput
VersionInfoProductName=Playlist Studio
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
ShowLanguageDialog=yes
UsePreviousLanguage=yes
CloseApplications=no
RestartApplications=no
[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
[CustomMessages]
turkish.DesktopShortcut=Masaüstü kısayolu oluştur
english.DesktopShortcut=Create a desktop shortcut
[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopShortcut}"; GroupDescription: "{cm:AdditionalIcons}"
[Files]
Source: "..\dist\PlaylistStudio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{autodesktop}\Playlist Studio"; Filename: "{app}\PlaylistStudio.exe"; Tasks: desktopicon
Name: "{autoprograms}\Playlist Studio"; Filename: "{app}\PlaylistStudio.exe"
[Run]
Filename: "{app}\PlaylistStudio.exe"; Description: "{cm:LaunchProgram,Playlist Studio}"; Flags: nowait postinstall skipifsilent runasoriginaluser
