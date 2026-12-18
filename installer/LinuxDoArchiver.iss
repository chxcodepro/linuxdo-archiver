; 新帖存档的安装程序（Inno Setup 7）
; 先跑 scripts\build.ps1 打包出 dist\LinuxDoArchiver，再用 ISCC 编译本脚本；build.ps1 -Setup 会自动做这两步
; 版本号用编译当天的日期，比如 2026.12.18

#define AppName "LINUX DO 新帖存档"
#define ShortName "新帖存档"
#define AppExe "LinuxDoArchiver.exe"
#ifndef AppVersion
  #define AppVersion GetDateTimeString('yyyy/mm/dd', '.', '')
#endif
#define RunKey "Software\Microsoft\Windows\CurrentVersion\Run"
#define RunName "LinuxDoArchiver"

[Setup]
; AppId 固定不变，升级时才能认出是同一个程序
AppId={{4DAE9763-51A7-4975-9766-6E824A30B3C9}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
VersionInfoVersion={#AppVersion}
VersionInfoDescription={#AppName} 安装程序
; 装在当前用户名下，不弹管理员确认；开机自启写在当前用户的启动项里
PrivilegesRequired=lowest
DefaultDirName={code:DefaultDir}
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile=..\build\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
OutputDir=..\dist
OutputBaseFilename=LinuxDoArchiver-Setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern dynamic
ShowLanguageDialog=no
; 正在运行的程序由下面的 [Code] 按进程号关掉；万一没关掉，再让 Windows 帮忙关
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "chs"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Messages]
FinishedLabel=已经装好了。%n%n还差一步：在 Chrome 里打开 chrome://extensions，打开右上角的「开发者模式」，点「加载已解压的扩展程序」，选安装目录下的 extension 文件夹。以后更新时，在同一页点扩展卡片上的「重新加载」。

[Tasks]
Name: "autostart"; Description: "开机自动在后台运行（推荐，浏览器关着也能存）"
Name: "desktopicon"; Description: "在桌面建快捷方式"; Flags: unchecked

[InstallDelete]
; 升级时清掉旧版的程序文件，免得新旧混在一起；data 文件夹（存档库、图片附件、日志）不动
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\LinuxDoArchiver\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\extension\*"; DestDir: "{app}\extension"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#ShortName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#ShortName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
; 和托盘菜单「开机自启」写的完全一样，菜单上的勾才对得上
Root: HKCU; Subkey: "{#RunKey}"; ValueType: string; ValueName: "{#RunName}"; ValueData: """{app}\{#AppExe}"" --background"; Tasks: autostart

[Run]
Filename: "{app}\{#AppExe}"; Description: "现在启动，并打开查看页面"; Flags: postinstall nowait skipifsilent
Filename: "{app}\extension"; Description: "打开扩展文件夹（在 Chrome 里加载要用）"; Flags: postinstall shellexec skipifsilent unchecked

[Code]
// 默认装到 D:\project_resource；没有 D 盘的电脑装到用户自己的程序目录
function DefaultDir(Param: String): String;
begin
  if DirExists('D:\') then
    Result := 'D:\project_resource\LinuxDoArchiver'
  else
    Result := ExpandConstant('{localappdata}\Programs\LinuxDoArchiver');
end;

// 按 data\ldarchiver.pid 里的进程号关掉正在运行的程序，同时核对进程名，不会误关别的程序
procedure StopRunning(Dir: String);
var
  PidText: AnsiString;
  Pid, Code: Integer;
begin
  if not LoadStringFromFile(AddBackslash(Dir) + 'data\ldarchiver.pid', PidText) then
    Exit;
  Pid := StrToIntDef(Trim(String(PidText)), 0);
  if Pid <= 0 then
    Exit;
  Exec(ExpandConstant('{sys}\taskkill.exe'),
    Format('/F /FI "PID eq %d" /FI "IMAGENAME eq {#AppExe}"', [Pid]),
    '', SW_HIDE, ewWaitUntilTerminated, Code);
  Sleep(1000);
end;

// 只删指向这个安装目录的自启项；别处装的那份不碰
procedure RemoveAutostartIfOurs;
var
  Value: String;
begin
  if RegQueryStringValue(HKCU, '{#RunKey}', '{#RunName}', Value) then
    if Pos(Lowercase(ExpandConstant('{app}\{#AppExe}')), Lowercase(Value)) > 0 then
      RegDeleteValue(HKCU, '{#RunKey}', '{#RunName}');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  StopRunning(ExpandConstant('{app}'));
  Result := '';
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and not WizardIsTaskSelected('autostart') then
    RemoveAutostartIfOurs;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
begin
  if CurUninstallStep = usUninstall then
  begin
    StopRunning(ExpandConstant('{app}'));
    RemoveAutostartIfOurs;
  end;
  if CurUninstallStep = usPostUninstall then
  begin
    DataDir := ExpandConstant('{app}\data');
    if DirExists(DataDir) and not UninstallSilent then
      MsgBox('程序已卸载。存档数据（帖子、图片、附件）还留在：' + #13#10 + DataDir + #13#10#13#10 +
        '重新安装到同一个位置会接着用；不需要了可以手动删掉这个文件夹。', mbInformation, MB_OK);
  end;
end;
