; Instalador do NETRA Central para Windows (Inno Setup 6). Instala só para o usuário atual (sem administrador).
; Compilar:  ISCC.exe /DAppVersion=0.1.9 packaging\windows\netra.iss  (a pasta dist\netra-central deve existir)
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{B7C2E4D1-6A5F-4F0E-9C4B-5E1A7D3F2A10}
AppName=NETRA Central
AppVersion={#AppVersion}
AppPublisher=NETRA
DefaultDirName={localappdata}\Programs\NETRA Central
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\..\dist-installer
OutputBaseFilename=NETRA-Central-Setup
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\netra-central.exe
WizardStyle=modern

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar um atalho na Área de Trabalho"; Flags: checkedonce

[Files]
Source: "..\..\dist\netra-central\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\NETRA Central"; Filename: "{app}\netra-central.exe"
Name: "{autodesktop}\NETRA Central"; Filename: "{app}\netra-central.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\netra-central.exe"; Description: "Abrir o NETRA Central agora"; Flags: nowait postinstall skipifsilent

[Messages]
FinishedLabel=O NETRA Central foi instalado. Seus dados (banco, certificado, credenciais e backups) ficam em %LOCALAPPDATA%\NETRA e NÃO são apagados ao desinstalar.
