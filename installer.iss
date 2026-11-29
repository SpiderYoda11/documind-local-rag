[Setup]
AppName=DocuMind Local RAG
AppVersion=1.0.0
DefaultDirName={autopf}\DocuMind
DefaultGroupName=DocuMind
OutputDir=dist\installer
OutputBaseFilename=DocuMind-Setup-v1.0.0
Compression=lzma2/ultra64
SolidCompression=yes
DiskSpanning=yes
SlicesPerDisk=1
DiskSliceSize=1500000000
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Files]
Source: "dist\DocuMind\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\DocuMind"; Filename: "{app}\DocuMind.UI.exe"
Name: "{autodesktop}\DocuMind"; Filename: "{app}\DocuMind.UI.exe"

[Run]
Filename: "{app}\DocuMind.UI.exe"; Description: "Iniciar DocuMind"; Flags: nowait postinstall skipifsilent