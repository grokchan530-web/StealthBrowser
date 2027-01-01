[Setup]
AppName=StealthBrowser
AppVersion=0.1.0
DefaultDirName={localappdata}\Programs\StealthBrowser
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\release
OutputBaseFilename=StealthBrowser-Windows-x64
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\StealthBrowser.exe
[Files]
Source: "..\dist\StealthBrowser\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{userprograms}\StealthBrowser"; Filename: "{app}\StealthBrowser.exe"
