$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$uv = "C:\Users\allis\.local\bin\uv.exe"
if (-not (Get-Command $uv -ErrorAction SilentlyContinue)) {
    $uv = (Get-Command uv -ErrorAction Stop).Source
}

Write-Host "[1/3] Creating isolated .venv via uv (Python 3.12)..."
& $uv venv --python "C:\Users\allis\AppData\Roaming\uv\python\cpython-3.12.14-windows-x86_64-none\python.exe" .venv --clear

Write-Host "[2/3] Installing PyInstaller + pywebview inside .venv..."
& $uv pip install --python .\.venv\Scripts\python.exe pyinstaller pywebview

Write-Host "[3/3] Building standalone desktop FO4-Keybind-Studio.exe..."
& .\.venv\Scripts\pyinstaller.exe `
    --onefile `
    --windowed `
    --clean `
    --noconfirm `
    --name "FO4-Keybind-Studio" `
    --collect-submodules tkinter `
    --collect-all webview `
    --collect-submodules pythonnet `
    --collect-submodules clr_loader `
    keybinds_studio.py

$exe = Join-Path $PSScriptRoot "dist\FO4-Keybind-Studio.exe"
if (-not (Test-Path $exe)) {
    throw "Build failed: $exe not created."
}
$info = Get-Item $exe
Write-Host "Build OK: $($info.FullName) ($([Math]::Round($info.Length / 1MB, 2)) MB)"
