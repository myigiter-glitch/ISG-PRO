[Setup]
AppId={{A8F5A0E2-9F12-4B7E-9B34-8C7A1D2E2026}}
AppName=ISG PRO
AppVersion=0.3.0
AppPublisher=ISG PRO
DefaultDirName={autopf}\ISG PRO
DefaultGroupName=ISG PRO
OutputDir=installer
OutputBaseFilename=ISG_PRO_Kurulum
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin

[Files]
Source: "dist\ISG_PRO.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\ISG PRO"; Filename: "{app}\ISG_PRO.exe"
Name: "{autodesktop}\ISG PRO"; Filename: "{app}\ISG_PRO.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Masaüstüne kısayol oluştur"; GroupDescription: "Ek seçenekler:"

[Run]
Filename: "{app}\ISG_PRO.exe"; Description: "ISG PRO uygulamasını başlat"; Flags: nowait postinstall skipifsilent
