param(
    [string]$Endpoint = "http://127.0.0.1:9222",
    [string]$OutputDirectory = ".\rea-evidence",
    [int]$ObservationMs = 60000
)

$ErrorActionPreference = "Stop"

$node = (node --version).Trim().TrimStart("v")
try { $nodeVersion = [version]$node } catch { throw "Node.js version could not be parsed: $node" }
$nodeSupported = (
    ($nodeVersion.Major -eq 22 -and $nodeVersion -ge [version]"22.23.4") -or
    ($nodeVersion.Major -eq 24 -and $nodeVersion -ge [version]"24.22.1") -or
    ($nodeVersion.Major -eq 26 -and $nodeVersion -ge [version]"26.12.1") -or
    $nodeVersion.Major -gt 26
)
if (-not $nodeSupported) {
    throw "REA requires Node 22.23.4+, 24.22.1+ or 26.12.1+. Current version: $node"
}

$reaShim = Get-Command rea.cmd -ErrorAction SilentlyContinue
$reaPrefix = @()
if ($reaShim) {
    $reaCommand = $reaShim.Source
} else {
    $reaCommand = (Get-Command npx.cmd -ErrorAction Stop).Source
    $reaPrefix = @("-y", "rea-agents@latest")
}

New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$outputRoot = (Resolve-Path $OutputDirectory).Path
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"

function Invoke-Rea {
    param([string[]]$CommandArguments)
    & $script:reaCommand @script:reaPrefix @CommandArguments
    if ($LASTEXITCODE -ne 0) {
        throw "REA command failed: $($CommandArguments -join ' ') (exit $LASTEXITCODE)"
    }
}

$targetsPath = Join-Path $outputRoot "targets-$timestamp.json"
Write-Host "Discovering CEF targets at $Endpoint ..."
$targets = Invoke-Rea @("list-browser-targets", $Endpoint, "--json")
$targets | Set-Content -Path $targetsPath -Encoding utf8
$targets | Write-Output

$targetId = Read-Host "Paste the target_id for the Naruto Online game page"
if ([string]::IsNullOrWhiteSpace($targetId)) {
    throw "A target_id from list-browser-targets is required."
}

$pagePath = Join-Path $outputRoot "page-$timestamp.json"
Write-Host "Capturing passive page evidence (DOM, accessibility, scripts and resources)..."
$page = Invoke-Rea @(
    "inspect-web-page", $Endpoint, $targetId,
    "--observation-ms", "1000",
    "--include-accessibility-text",
    "--include-script-sources",
    "--json"
)
$page | Set-Content -Path $pagePath -Encoding utf8

$bundlePath = Join-Path $outputRoot "bundle-$timestamp.json"
Write-Host "Analyzing the JavaScript bundle statically..."
$bundle = Invoke-Rea @("analyze-web-bundle", $Endpoint, $targetId, "--json")
$bundle | Set-Content -Path $bundlePath -Encoding utf8

Write-Host ""
Write-Host "The next observation is passive. When it starts, navigate manually through the game screens."
Read-Host "Press Enter when you are ready to begin the $ObservationMs ms observation window"

$sessionPath = Join-Path $outputRoot "session-$timestamp.json"
$session = Invoke-Rea @(
    "observe-web-session", $Endpoint, $targetId,
    "--observation-ms", "$ObservationMs",
    "--json"
)
$session | Set-Content -Path $sessionPath -Encoding utf8

Write-Host ""
Write-Host "REA evidence saved locally:"
Write-Host "  $targetsPath"
Write-Host "  $pagePath"
Write-Host "  $bundlePath"
Write-Host "  $sessionPath"
Write-Host "Review script sources, URLs and console text for secrets before sharing any evidence."
