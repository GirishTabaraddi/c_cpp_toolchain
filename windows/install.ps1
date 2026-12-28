# Step 1 (this script): download + verify the pinned Python.  Step 2: that Python installs the rest.
# Needs: Windows 10 or later (PowerShell 5.1 and the built-in tar.exe).
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$Here  = Split-Path -Parent $MyInvocation.MyCommand.Path
$TC    = Split-Path -Parent $Here
$Tools = Join-Path $Here 'tools'
$Py    = Join-Path $Tools 'python\python.exe'

$row = Get-Content (Join-Path $Here 'tools.tsv') |
    Where-Object { $_.Trim() -and -not $_.TrimStart().StartsWith('#') } |
    ForEach-Object { $f = $_ -split "`t"; [pscustomobject]@{ Name = $f[0]; Version = $f[1]; Sha = $f[2]; Root = $f[3]; Url = $f[5] } } |
    Where-Object { $_.Name -eq 'python' } | Select-Object -First 1
if (-not $row) { Write-Error "no 'python' line in $Here\tools.tsv"; exit 1 }

$marker = Join-Path $Tools 'python\.installed'
$current = if (Test-Path $marker) { (Get-Content $marker -Raw).Trim() } else { '' }

if (-not (Test-Path $Py) -or $current -ne $row.Sha) {
    if (-not (Get-Command tar.exe -ErrorAction SilentlyContinue)) {
        Write-Error 'tar.exe not found (it ships with Windows 10 version 1803 and later).'; exit 1
    }
    Write-Host "Installing Python ($($row.Version))..."
    $cache = Join-Path $Tools '.cache'
    New-Item -ItemType Directory -Force -Path $cache | Out-Null
    $archive = Join-Path $cache 'python.tar.gz'
    $hash = ''
    if (Test-Path $archive) { $hash = (Get-FileHash $archive -Algorithm SHA256).Hash.ToLower() }
    if ($hash -ne $row.Sha) {
        Invoke-WebRequest -UseBasicParsing -Uri $row.Url -OutFile $archive
        $hash = (Get-FileHash $archive -Algorithm SHA256).Hash.ToLower()
    }
    if ($hash -ne $row.Sha) {
        Remove-Item $archive -Force
        Write-Error "checksum mismatch for the Python download (expected $($row.Sha), got $hash)"; exit 1
    }
    $tmp = Join-Path $Tools 'python.tmp'
    $dst = Join-Path $Tools 'python'
    if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
    if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $tmp | Out-Null
    & tar.exe -xzf $archive -C $tmp "--strip-components=$($row.Root)"
    if ($LASTEXITCODE -ne 0) { Write-Error 'unpacking Python failed'; exit 1 }
    Set-Content -Path (Join-Path $tmp '.installed') -Value $row.Sha
    Move-Item $tmp $dst
    Remove-Item $archive -Force
}

$action = @($args); if ($action.Count -eq 0) { $action = @('sync') }
& $Py (Join-Path $TC 'workflow\ws.py') tools @action
exit $LASTEXITCODE
