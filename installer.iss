[Setup]
AppName={#Name}
AppVersion=1.0.0
DefaultDirName={localappdata}\Programs\{#Name}
PrivilegesRequired=lowest
OutputDir=installer
OutputBaseFilename={#Name}-Setup
[Files]
Source: "{#Source}\*"; DestDir: "{app}"; Flags: recursesubdirs
[Icons]
Name: "{userprograms}\{#Name}"; Filename: "{app}\{#Name}.exe"
Name: "{userdesktop}\{#Name}"; Filename: "{app}\{#Name}.exe"
