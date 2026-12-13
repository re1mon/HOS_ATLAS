param(
    [switch]$CreateZip,
    [switch]$PluginOnly
)

$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $PSScriptRoot
$manifest = Get-Content (Join-Path $project "eagle_plugin\manifest.json") -Raw | ConvertFrom-Json
$version = $manifest.version
$releaseRoot = Join-Path $project "output\releases"
$pluginRoot = Join-Path $releaseRoot ("HOS_ATLAS_Eagle_" + $version)
$runtimeRoot = Join-Path $releaseRoot ("HOS_ATLAS_Runtime_" + $version)

if ($PluginOnly) {
    $pluginRequired = @(
        "eagle_plugin\manifest.json",
        "eagle_plugin\index.html",
        "eagle_plugin\logo.png"
    )
    $pluginMissing = @($pluginRequired | Where-Object { -not (Test-Path -LiteralPath (Join-Path $project $_)) })
    if ($pluginMissing.Count) { throw "ATLAS plugin preflight failed. Missing: $($pluginMissing -join ', ')" }
    if (Test-Path -LiteralPath $pluginRoot) { Remove-Item -LiteralPath $pluginRoot -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $pluginRoot | Out-Null
    Copy-Item -Path (Join-Path $project "eagle_plugin\*") -Destination $pluginRoot -Recurse -Force
    $submission = Join-Path $releaseRoot ("HOS_ATLAS_" + $version + ".eagleplugin")
    if (Test-Path -LiteralPath $submission) { Remove-Item -LiteralPath $submission -Force }
    $submissionZip = "$submission.zip"
    Compress-Archive -Path (Join-Path $pluginRoot '*') -DestinationPath $submissionZip -Force
    Move-Item -LiteralPath $submissionZip -Destination $submission -Force
    Write-Host "Prepared plugin folder: $pluginRoot"
    Write-Host "Prepared Eagle submission: $submission"
    return
}

$runtimeSource = Get-ChildItem -LiteralPath $releaseRoot -Directory -Filter "HOS_ATLAS_Runtime_*" |
    Where-Object { $_.FullName -ne $runtimeRoot } |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
$runtimeSourceIsCurrent = $false
if (-not $runtimeSource -and (Test-Path -LiteralPath $runtimeRoot)) {
    $runtimeSource = Get-Item -LiteralPath $runtimeRoot
    $runtimeSourceIsCurrent = $true
}

if (Test-Path -LiteralPath $pluginRoot) { Remove-Item -LiteralPath $pluginRoot -Recurse -Force }
if ((Test-Path -LiteralPath $runtimeRoot) -and -not $runtimeSourceIsCurrent) { Remove-Item -LiteralPath $runtimeRoot -Recurse -Force }
New-Item -ItemType Directory -Force -Path $pluginRoot,$runtimeRoot | Out-Null

$required = @(
    "eagle_plugin\manifest.json",
    "eagle_plugin\index.html",
    "eagle_plugin\logo.png",
    "atlas_lab\server.py",
    "config",
    "vocabulary\atlas_cinematic_v2.json",
    "licenses\QWEN_RESEARCH_LICENSE.txt"
)
$missing = @($required | Where-Object { -not (Test-Path -LiteralPath (Join-Path $project $_)) })
if ($missing.Count) { throw "ATLAS release preflight failed. Missing: $($missing -join ', ')" }
if (-not $runtimeSource) { throw "No existing ATLAS runtime package was found. Keep one runtime release as the base for future plugin updates." }
foreach ($relative in @("third_party\python\python.exe", "third_party\ollama\ollama.exe", "models\manifests-v2\ollama.com\library\qwen2.5vl\3b")) {
    if (-not (Test-Path -LiteralPath (Join-Path $runtimeSource.FullName $relative))) { throw "Runtime base is incomplete. Missing: $relative" }
}

Copy-Item -Path (Join-Path $project "eagle_plugin\*") -Destination $pluginRoot -Recurse -Force
if (-not $runtimeSourceIsCurrent) {
    Copy-Item -Path (Join-Path $runtimeSource.FullName "*") -Destination $runtimeRoot -Recurse -Force
}
Copy-Item -LiteralPath (Join-Path $project "atlas_lab") -Destination $runtimeRoot -Recurse -Force
Copy-Item -LiteralPath (Join-Path $project "config") -Destination $runtimeRoot -Recurse -Force
New-Item -ItemType Directory -Force -Path (Join-Path $runtimeRoot "config\ollama_home") | Out-Null
Copy-Item -LiteralPath (Join-Path $project "vocabulary") -Destination $runtimeRoot -Recurse -Force
if (Test-Path -LiteralPath (Join-Path $runtimeRoot "licenses")) { Remove-Item -LiteralPath (Join-Path $runtimeRoot "licenses") -Recurse -Force }
Copy-Item -LiteralPath (Join-Path $project "licenses") -Destination $runtimeRoot -Recurse -Force

$pythonPth = Join-Path $runtimeRoot "third_party\python\python310._pth"
if (Test-Path -LiteralPath $pythonPth) {
    $pthLines = @(Get-Content -LiteralPath $pythonPth)
    if (-not ($pthLines -contains "..\..")) { $pthLines += "..\.." }
    if (-not ($pthLines -contains "site-packages")) { $pthLines += "site-packages" }
    if (-not ($pthLines -contains "import site")) { $pthLines += "import site" }
    Set-Content -LiteralPath $pythonPth -Value $pthLines -Encoding ASCII
}

$runtimeManifest = [ordered]@{
    format = 1
    version = $version
    name = "HOS ATLAS portable runtime"
    model = "qwen2.5vl:3b"
    required_paths = @(
        "atlas_lab\server.py",
        "third_party\python\python.exe",
        "third_party\ollama\ollama.exe",
        "models\manifests-v2\ollama.com\library\qwen2.5vl\3b",
        "config",
        "vocabulary\atlas_cinematic_v2.json",
        "licenses\QWEN_RESEARCH_LICENSE.txt"
    )
    license_notice = "Third-party license files remain in their bundled runtime directories."
}
$runtimeManifest | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $runtimeRoot "atlas_runtime.json") -Encoding UTF8

if ($CreateZip) {
    foreach ($folder in @($pluginRoot,$runtimeRoot)) {
        $zip = "$folder.zip"
        if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
        & tar.exe -a -c -f $zip -C $folder .
        if ($LASTEXITCODE -ne 0) { throw "Could not create $zip" }
    }

    $submission = Join-Path $releaseRoot ("HOS_ATLAS_" + $version + ".eagleplugin")
    if (Test-Path -LiteralPath $submission) { Remove-Item -LiteralPath $submission -Force }
    $submissionZip = "$submission.zip"
    Compress-Archive -Path (Join-Path $pluginRoot '*') -DestinationPath $submissionZip -Force
    Move-Item -LiteralPath $submissionZip -Destination $submission -Force
    Write-Host "Prepared Eagle submission: $submission"
}

Write-Host "Prepared plugin: $pluginRoot"
Write-Host "Prepared runtime: $runtimeRoot"
