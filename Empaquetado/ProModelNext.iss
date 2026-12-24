#define MyAppName "ProModel Next"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "RobDev512"
#define MyAppExeName "ProModelNext.exe"

#ifndef MyAppFilesDir
#define MyAppFilesDir "..\dist\ProModelNext"
#endif
#ifndef MyAppOutputDir
#define MyAppOutputDir "..\dist\Instalador"
#endif

[Setup]
InfoBeforeFile={#MyAppFilesDir}\_internal\AvisosTerceros\LEEME.txt
AppId={{3677B523-FB2A-49AC-9B86-D4F2DB2F53E7}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\ProModel Next
DefaultGroupName=ProModel Next
UninstallDisplayIcon={app}\{#MyAppExeName}
OutputDir={#MyAppOutputDir}
OutputBaseFilename=ProModel.Next.{#MyAppVersion}.Setup
SetupIconFile=ProModelNext.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
CloseApplications=yes
RestartApplications=no
ChangesAssociations=yes

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos adicionales:"; Flags: unchecked
Name: "asociar"; Description: "Abrir los archivos .pmnext con ProModel Next"; GroupDescription: "Archivos:"
Name: "avisos"; Description: "Avisarme cuando haya una versión nueva, aunque la app esté cerrada"; GroupDescription: "Actualizaciones:"

; Al actualizar se retiran las bibliotecas de la versión anterior. Los modelos no están en esta carpeta.
[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "{#MyAppFilesDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\docs\Manual de ProModel Next.pdf"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion

[Icons]
Name: "{group}\ProModel Next"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Manual de ProModel Next"; Filename: "{app}\Manual de ProModel Next.pdf"
Name: "{autodesktop}\ProModel Next"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Classes\.pmnext"; ValueType: string; ValueName: ""; ValueData: "ProModelNext.Modelo"; Flags: uninsdeletevalue uninsdeletekeyifempty; Tasks: asociar
Root: HKCU; Subkey: "Software\Classes\ProModelNext.Modelo"; ValueType: string; ValueName: ""; ValueData: "Modelo de ProModel Next"; Flags: uninsdeletekey; Tasks: asociar
Root: HKCU; Subkey: "Software\Classes\ProModelNext.Modelo\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#MyAppExeName},0"; Tasks: asociar
Root: HKCU; Subkey: "Software\Classes\ProModelNext.Modelo\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#MyAppExeName}"" ""%1"""; Tasks: asociar

; La tarea programada es de la persona que instala y revisa una vez al día. También se cambia desde Ayuda.
[Run]
Filename: "{app}\{#MyAppExeName}"; Parameters: "--avisos activar"; StatusMsg: "Activando los avisos…"; Tasks: avisos
Filename: "{app}\{#MyAppExeName}"; Parameters: "--avisos quitar"; Tasks: not avisos
Filename: "{app}\{#MyAppExeName}"; Description: "Abrir ProModel Next"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{sys}\schtasks.exe"; Parameters: "/Delete /TN ""ProModel Next - Buscar actualizaciones"" /F"; Flags: runhidden; RunOnceId: "QuitarAvisos"

; Si la persona quitó los avisos desde Ayuda, actualizar no los vuelve a proponer.
[Code]
procedure CurPageChanged(CurPageID: Integer);
var
  Valor: String;
begin
  if (CurPageID = wpSelectTasks) and RegQueryStringValue(HKCU, 'Software\ProModelNext\ProModelNext', 'update_task', Valor) then
    if Valor = 'false' then
      WizardSelectTasks('!avisos')
    else
      WizardSelectTasks('avisos');
end;
