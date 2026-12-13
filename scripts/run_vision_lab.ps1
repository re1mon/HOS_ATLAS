param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$ReferenceFolder,
    [int]$Limit = 5,
    [string]$Model = "qwen2.5vl:3b"
    ,[string]$Output = "output\vision_lab"
    ,[switch]$NoCache
)

$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $PSScriptRoot
$ollama = Join-Path $project "third_party\ollama\ollama.exe"
$models = Join-Path $project "models"
$ollamaHome = Join-Path $project "config\ollama_home"
$temp = Join-Path $project "temp"
New-Item -ItemType Directory -Force -Path $models, $ollamaHome, $temp | Out-Null

if (-not (Test-Path -LiteralPath $ollama)) {
    throw "Project-local Ollama was not found: $ollama"
}
if (-not (Test-Path -LiteralPath $ReferenceFolder -PathType Container)) {
    throw "Reference folder was not found: $ReferenceFolder"
}

$env:OLLAMA_MODELS = $models
$env:OLLAMA_HOST = "127.0.0.1:11434"
$env:USERPROFILE = $ollamaHome
$env:TEMP = $temp
$env:TMP = $temp
$existingIds = @(Get-Process -Name ollama -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id)
$server = Start-Process -FilePath $ollama -ArgumentList "serve" -WorkingDirectory $project -WindowStyle Hidden -PassThru

try {
    Start-Sleep -Seconds 3
    & $ollama show $Model | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Ollama model is not available locally: $Model"
    }
    $arguments = @("-m", "atlas_lab.run_lab", $ReferenceFolder, "--backend", "ollama", "--model", $Model, "--limit", $Limit, "--output", $Output)
    if ($NoCache) { $arguments += "--no-cache" }
    & python @arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Vision Lab failed with exit code $LASTEXITCODE"
    }
}
finally {
    for ($attempt = 0; $attempt -lt 5; $attempt++) {
        Start-Sleep -Milliseconds 500
        $newProcesses = @(Get-Process -Name ollama -ErrorAction SilentlyContinue | Where-Object { $existingIds -notcontains $_.Id })
        foreach ($process in $newProcesses) {
            Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
        }
    }
}
