# Playlist Studio: build only the runnable Windows application (no Setup).
param([string]$Version)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
if ([string]::IsNullOrWhiteSpace($Version) -or $Version -cnotmatch '^[0-9]{1,5}\.[0-9]{1,5}\.[0-9]{1,5}(?:\.[0-9]{1,5})?$') {
    Write-Error 'Geçerli bir -Version belirtin (örnek: .\build-windows.ps1 -Version 1.0.0).'
    exit 2
}
$parts = @($Version.Split('.') | ForEach-Object { [int64]::Parse($_) })
if (@($parts | Where-Object { $_ -gt 65535 }).Count -ne 0) {
    Write-Error 'Sürüm bileşenleri 0 ile 65535 arasında olmalıdır.'
    exit 2
}
$python = Get-Command py -ErrorAction SilentlyContinue
if ($python) { $pythonExe = $python.Source; $pythonArgs = @('-3') }
else {
    $python = Get-Command python -ErrorAction SilentlyContinue
    if (-not $python) { Write-Error 'Python 3 bulunamadı (py veya python gerekli).'; exit 3 }
    $pythonExe = $python.Source
    $pythonArgs = @()
}
Push-Location $root
try {
    # Do not run an installer or modify a user's application/profile.
    # Preserve dependency installation used by the current Windows build.
    & $pythonExe @pythonArgs -m pip install -r (Join-Path $root 'requirements-build.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Windows derleme bağımlılıkları kurulamadı.' }
    # Existing isolated test runner: disposable LOCALAPPDATA, no Spotify writes.
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root 'scripts\test-local-windows.ps1') -IncludeApplicationTests
    if ($LASTEXITCODE -ne 0) { throw 'Yerel Windows testleri başarısız.' }
    & $pythonExe @pythonArgs -B packaging/build_runtime.py --version $Version
    if ($LASTEXITCODE -ne 0) { throw 'Windows EXE derlemesi başarısız.' }
    Write-Host "Windows uygulaması hazır: $(Join-Path $root 'dist\PlaylistStudio.exe')"
}
catch {
    Write-Error $_
    exit 1
}
finally { Pop-Location }
