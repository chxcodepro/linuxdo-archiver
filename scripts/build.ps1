# 打包成 exe，并装到 D:\project_resource\LinuxDoArchiver（装的时候保留 data 文件夹）
# 用法：powershell -ExecutionPolicy Bypass -File scripts\build.ps1 [-NoInstall] [-SkipBuild] [-Setup] [-Target 安装目录]
# -Setup：另外生成安装程序 dist\LinuxDoArchiver-Setup-日期.exe（要先把 Inno Setup 7 装到 D:\project_resource\InnoSetup）
param([switch]$NoInstall, [switch]$SkipBuild, [switch]$Setup, [string]$Target = 'D:\project_resource\LinuxDoArchiver',
      [string]$Iscc = 'D:\project_resource\InnoSetup\ISCC.exe')
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Py = Join-Path $env:ProgramFiles 'Python313\python.exe'
$Venv = Join-Path $Root '.venv-build'
$Build = Join-Path $Root 'build'
$Dist = Join-Path $Root 'dist'
$Exe = Join-Path $Target 'LinuxDoArchiver.exe'

# PyInstaller 默认把缓存写到 C 盘 AppData，改到项目的 build 目录；pip 不留缓存
$env:PYINSTALLER_CONFIG_DIR = Join-Path $Build 'pyinstaller-config'
$env:PIP_NO_CACHE_DIR = '1'
$env:PIP_DISABLE_PIP_VERSION_CHECK = '1'

if (-not $SkipBuild) {
if (-not (Test-Path (Join-Path $Venv 'Scripts\python.exe'))) {
    Write-Host '建打包用的虚拟环境'
    & $Py -m venv $Venv
}
$VPy = Join-Path $Venv 'Scripts\python.exe'
& $VPy -m pip install -q pyinstaller==6.22.3 pystray==0.19.5 pillow==13.0.0
if ($LASTEXITCODE) { throw 'pip 安装失败' }

New-Item -ItemType Directory -Force $Build | Out-Null
$Ico = Join-Path $Build 'icon.ico'
& $VPy -c "import sys; sys.path.insert(0, r'$Root\server'); from tray import make_icon; make_icon(256).save(r'$Ico', sizes=[(16,16),(20,20),(24,24),(32,32),(40,40),(48,48),(64,64),(128,128),(256,256)])"
if ($LASTEXITCODE) { throw '生成图标失败' }

Write-Host '打包中'
& (Join-Path $Venv 'Scripts\pyinstaller.exe') --noconfirm --clean --log-level WARN --onedir --windowed `
    --name LinuxDoArchiver --icon $Ico --paths (Join-Path $Root 'server') `
    --add-data "$Root\server\static;static" `
    --distpath $Dist --workpath (Join-Path $Build 'work') --specpath $Build `
    (Join-Path $Root 'server\tray.py')
if ($LASTEXITCODE) { throw '打包失败' }
Write-Host "打包完成：$Dist\LinuxDoArchiver"
}
if ($Setup) {
    if (-not (Test-Path -LiteralPath $Iscc)) { throw "找不到 Inno Setup 编译器：$Iscc" }
    Get-ChildItem -LiteralPath $Dist -Filter 'LinuxDoArchiver-Setup-*.exe' | Remove-Item -Force
    & $Iscc /Qp (Join-Path $Root 'installer\LinuxDoArchiver.iss')
    if ($LASTEXITCODE) { throw '生成安装程序失败' }
    Get-ChildItem -LiteralPath $Dist -Filter 'LinuxDoArchiver-Setup-*.exe' | ForEach-Object { Write-Host "安装程序：$($_.FullName)" }
}
if ($NoInstall) { exit 0 }

# 装之前先关掉正在运行的（按进程号，并核对是这个目录下的 exe）
$PidFile = Join-Path $Target 'data\ldarchiver.pid'
if (Test-Path -LiteralPath $PidFile) {
    $id = (Get-Content -LiteralPath $PidFile -Raw).Trim()
    $p = Get-Process -Id $id -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $Exe }
    if ($p) { Write-Host "先关掉正在运行的（进程号 $id）"; Stop-Process -Id $id -Force; Start-Sleep -Seconds 1 }
}
# 换掉旧的程序文件，data 文件夹（数据库、日志）原样保留。不用 robocopy /MIR：它的 /XD 挡不住删除目标里的 data
New-Item -ItemType Directory -Force $Target | Out-Null
Get-ChildItem -LiteralPath $Target -Force | Where-Object { $_.Name -ne 'data' } | Remove-Item -Recurse -Force
Copy-Item -Path (Join-Path $Dist 'LinuxDoArchiver\*') -Destination $Target -Recurse -Force
Write-Host "已装到：$Exe"
