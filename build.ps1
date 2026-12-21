# 构建单文件免安装版 vnc-lite.exe
# 用法：
#   .\build.ps1                          # 使用 PATH 中的 python（需带 tkinter）
#   .\build.ps1 -Python C:\Users\you\anaconda3\python.exe
param(
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$venv = Join-Path $PSScriptRoot ".venv-build"
$venvPython = Join-Path $venv "Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "创建隔离构建环境 $venv ..."
    & $Python -m venv $venv
}

# 在隔离环境中安装依赖与 PyInstaller，避免污染本机 Python
# （Anaconda 基础环境自带的旧版 pathlib 包会阻止 PyInstaller 运行）
& $venvPython -m pip install --quiet --disable-pip-version-check -r requirements.txt pyinstaller

& $venvPython -m PyInstaller --onefile --clean --noconfirm --name vnc-lite --console vnc_lite.py

$exe = Join-Path $PSScriptRoot "dist\vnc-lite.exe"
if (Test-Path $exe) {
    $size = [math]::Round((Get-Item $exe).Length / 1MB, 1)
    Write-Host "构建完成: $exe ($size MB)"
} else {
    throw "构建失败：未找到 $exe"
}
