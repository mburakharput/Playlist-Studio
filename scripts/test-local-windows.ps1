# Playlist Studio — yerel Windows testleri
# GitHub Actions kullanmaz; kurulum, güncelleme ve gerçek Spotify yazma işlemi yapmaz.
param([string]$Python = "py", [switch]$IncludeApplicationTests)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$oldLocal = $env:LOCALAPPDATA
$oldPython = $env:PYTHONDONTWRITEBYTECODE
$oldGitHub = $env:GITHUB_ACTIONS
$testRoot = Join-Path ([IO.Path]::GetTempPath()) ("playlist-studio-test-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $testRoot -Force | Out-Null
try {
    $env:LOCALAPPDATA = Join-Path $testRoot 'profile'
    $env:PYTHONDONTWRITEBYTECODE = '1'
    Remove-Item Env:GITHUB_ACTIONS -ErrorAction SilentlyContinue
    Push-Location $root
    try {
        & $Python -B -m unittest discover -s tests -p test_packaging_isolation.py -v
        if ($LASTEXITCODE -ne 0) { throw 'Packaging isolation tests failed' }
        & $Python -B -m unittest discover -s update_tests -v
        if ($LASTEXITCODE -ne 0) { throw 'Updater tests failed' }
        if ($IncludeApplicationTests) {
            & $Python -B -m unittest discover -s tests -v
            if ($LASTEXITCODE -ne 0) { throw 'Application tests failed' }
        }
    } finally { Pop-Location }
} finally {
    $env:LOCALAPPDATA = $oldLocal
    $env:PYTHONDONTWRITEBYTECODE = $oldPython
    if ($null -eq $oldGitHub) { Remove-Item Env:GITHUB_ACTIONS -ErrorAction SilentlyContinue }
    else { $env:GITHUB_ACTIONS = $oldGitHub }
    Remove-Item -LiteralPath $testRoot -Recurse -Force -ErrorAction SilentlyContinue
}
Write-Host 'Local tests completed. No installed application or Spotify account was changed.'
