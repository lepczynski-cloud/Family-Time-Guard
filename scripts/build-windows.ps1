$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Version = (Get-Content (Join-Path $Root "VERSION") -Raw).Trim()
$ShortVersion = $Version -replace "\.0$", ""
$Build = Join-Path $Root "build\windows"
$Dist = Join-Path $Root "dist"
$HostModule = Join-Path $Root "src\windows-host"
$InstallerModule = Join-Path $Root "src\windows-installer"
$HostExe = Join-Path $Build "FamilyTimeGuardHost.exe"
$PayloadStage = Join-Path $Build "payload\FamilyTimeGuard"
$PayloadZip = Join-Path $InstallerModule "payload.zip"
$InstallerExe = Join-Path $Dist "FamilyTimeGuard_Setup_v$ShortVersion.exe"

if (-not (Get-Command go -ErrorAction SilentlyContinue)) {
    throw "Go 1.23 or newer is required."
}

Remove-Item $Build -Recurse -Force -ErrorAction SilentlyContinue
New-Item $Build -ItemType Directory -Force | Out-Null
New-Item $Dist -ItemType Directory -Force | Out-Null

$OldGOOS = $env:GOOS
$OldGOARCH = $env:GOARCH
$OldCGO = $env:CGO_ENABLED

try {
    $env:GOOS = "windows"
    $env:GOARCH = "amd64"
    $env:CGO_ENABLED = "0"

    Push-Location $HostModule
    try {
        & go build -trimpath -ldflags "-s -w -H windowsgui" -o $HostExe .
        if ($LASTEXITCODE -ne 0) { throw "Building the Windows host failed." }
    } finally {
        Pop-Location
    }

    New-Item $PayloadStage -ItemType Directory -Force | Out-Null
    Copy-Item $HostExe (Join-Path $PayloadStage "FamilyTimeGuardHost.exe") -Force
    Copy-Item (Join-Path $Root "src\app") (Join-Path $PayloadStage "app") -Recurse -Force
    Get-ChildItem (Join-Path $PayloadStage "app") -Directory -Recurse -Force |
        Where-Object { $_.Name -eq "__pycache__" } |
        Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    Get-ChildItem (Join-Path $PayloadStage "app") -File -Recurse -Force |
        Where-Object { $_.Extension -in @(".pyc", ".pyo") } |
        Remove-Item -Force -ErrorAction SilentlyContinue

    Remove-Item $PayloadZip -Force -ErrorAction SilentlyContinue
    Compress-Archive -Path (Join-Path $Build "payload\FamilyTimeGuard") -DestinationPath $PayloadZip -CompressionLevel Optimal

    Push-Location $InstallerModule
    try {
        & go build -trimpath -ldflags "-s -w -H windowsgui" -o $InstallerExe .
        if ($LASTEXITCODE -ne 0) { throw "Building the Windows installer failed." }
    } finally {
        Pop-Location
    }

    $Hash = (Get-FileHash $InstallerExe -Algorithm SHA256).Hash.ToLowerInvariant()
    "$Hash  $([IO.Path]::GetFileName($InstallerExe))" | Set-Content (Join-Path $Dist "SHA256SUMS-windows.txt") -Encoding ascii
    Write-Host "Built: $InstallerExe"
    Write-Host "Version in VERSION file: $Version"
} finally {
    Remove-Item $PayloadZip -Force -ErrorAction SilentlyContinue
    $env:GOOS = $OldGOOS
    $env:GOARCH = $OldGOARCH
    $env:CGO_ENABLED = $OldCGO
}
