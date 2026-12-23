# Runs the tests, then builds dist\ztool.exe and its SHA-256 checksum.
#   python -m pip install -r requirements-dev.txt
#   powershell -ExecutionPolicy Bypass -File build.ps1
param([string]$Python = "python")

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Invoke-Python {
    & $Python @args
    if ($LASTEXITCODE -ne 0) { throw "Failed: python $args" }
}

Invoke-Python -m unittest

# Version details shown in the file's Properties window.
$version = (Invoke-Python -c "import ztool; print(ztool.__version__)").Trim()
$tuple = "(" + ($version -replace "\.", ", ") + ", 0)"
New-Item -ItemType Directory -Force build | Out-Null
@"
VSVersionInfo(
  ffi=FixedFileInfo(filevers=$tuple, prodvers=$tuple),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('FileDescription', 'ztool'),
      StringStruct('ProductName', 'ztool'),
      StringStruct('FileVersion', '$version'),
      StringStruct('ProductVersion', '$version'),
      StringStruct('OriginalFilename', 'ztool.exe')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"@ | Out-File build\version_info.txt -Encoding utf8

# Paths are absolute because PyInstaller resolves them from --specpath.
Invoke-Python -m PyInstaller --noconfirm --clean --onefile --windowed --name ztool `
    --icon "$PSScriptRoot\assets\ztool.ico" `
    --add-data "$PSScriptRoot\assets\ztool.ico;assets" `
    --version-file "$PSScriptRoot\build\version_info.txt" `
    --specpath build --log-level WARN main.py

$hash = (Get-FileHash dist\ztool.exe -Algorithm SHA256).Hash.ToLower()
"$hash  ztool.exe" | Out-File dist\ztool.exe.sha256 -Encoding ascii
Write-Host "Built dist\ztool.exe $version"
