# Build the native C# launcher and copy it to the workspace root.
#
# Requirements: Windows + the .NET Framework C# compiler (csc.exe), which ships
# with Windows 10/11. No Python packages, no PyInstaller, no temporary runtime
# extraction directory are needed.
#
# Run from anywhere:
#   powershell -ExecutionPolicy Bypass -File .\launcher\build_exe.ps1
param(
    [string]$Name = "StartBeautyDashboard"
)

$ErrorActionPreference = "Stop"
$launcherDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Split-Path -Parent $launcherDir
$workspaceRoot = Split-Path -Parent $projectRoot

$csc = Join-Path $env:WINDIR "Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (-not (Test-Path -LiteralPath $csc)) {
    throw "未找到 .NET Framework 4.x 的 csc.exe：$csc"
}

$distDir = Join-Path $launcherDir "dist"
New-Item -ItemType Directory -Force $distDir | Out-Null
$built = Join-Path $distDir "$Name.exe"
$source = Join-Path $launcherDir "Launcher.cs"

& $csc /nologo /optimize+ /target:exe /codepage:65001 "/out:$built" /r:System.dll $source
if ($LASTEXITCODE -ne 0) { throw "csc.exe 编译失败，退出码 $LASTEXITCODE" }

$target = Join-Path $workspaceRoot "启动美妆数据看板.exe"
Copy-Item -LiteralPath $built -Destination $target -Force
Write-Host "Built: $target"
Get-Item -LiteralPath $target | Select-Object Name, Length, LastWriteTime
