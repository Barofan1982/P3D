$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Test-Path ".venv")) {
    py -3.12 -m venv .venv
}

& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
& ".\.venv\Scripts\python.exe" -m pip install -r requirements-ai.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

if (Test-Path "build") {
    Remove-Item -Recurse -Force "build"
}
if (Test-Path "dist") {
    Remove-Item -Recurse -Force "dist"
}

& ".\.venv\Scripts\pyinstaller.exe" `
    --noconfirm `
    --clean `
    --windowed `
    --name P3D `
    --hidden-import onnxruntime `
    --add-data "config.json;." `
    P3D.py

New-Item -ItemType Directory -Force -Path "dist\P3D\output" | Out-Null
New-Item -ItemType Directory -Force -Path "dist\P3D\models" | Out-Null
Copy-Item "models\depth_vits_int8.onnx" "dist\P3D\models\depth_vits_int8.onnx" -Force
Copy-Item "models\README.txt" "dist\P3D\models\README.txt" -Force
Copy-Item "README.txt" "dist\P3D\README.txt" -Force

Write-Host ""
Write-Host "Portable build created:"
Write-Host "  $Root\dist\P3D\P3D.exe"
