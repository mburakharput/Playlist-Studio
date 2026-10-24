#ifndef AppVersion
#define AppVersion "4.3.1"
#endif
[Setup]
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
[Files]
Source: "..\dist\PlaylistStudio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{autoprograms}\PlaylistStudio"; Filename: "{app}\PlaylistStudio.exe"
[Run]
Filename: "{app}\PlaylistStudio.exe"; Description: "{cm:LaunchProgram,PlaylistStudio}"; Flags: nowait postinstall skipifsilent runasoriginaluser
