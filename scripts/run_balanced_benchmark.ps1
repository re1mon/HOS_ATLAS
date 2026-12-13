param(
    [string]$ReferenceFolder = "reference_images",
    [int]$Limit = 10,
    [string]$Model = "qwen2.5vl:3b"
)

$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $PSScriptRoot
$ollama = Join-Path $project "third_party\ollama\ollama.exe"
$env:OLLAMA_MODELS = Join-Path $project "models"
$env:OLLAMA_HOST = "127.0.0.1:11434"
$env:USERPROFILE = Join-Path $project "config\ollama_home"
$env:TEMP = Join-Path $project "temp"
$env:TMP = Join-Path $project "temp"
$env:PYTHONPATH = "$project;$project\third_party\opencv_4_13"
$existingIds = @(Get-Process -Name ollama -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id)
$server = Start-Process -FilePath $ollama -ArgumentList "serve" -WorkingDirectory $project -WindowStyle Hidden -PassThru
try {
    Start-Sleep -Seconds 3
    & python -m atlas_lab.benchmark_balanced (Join-Path $project $ReferenceFolder) --limit $Limit --model $Model
    if ($LASTEXITCODE -ne 0) { throw "Balanced benchmark failed with exit code $LASTEXITCODE" }
}
finally {
    for ($attempt = 0; $attempt -lt 5; $attempt++) {
        Start-Sleep -Milliseconds 500
        @(Get-Process -Name ollama -ErrorAction SilentlyContinue | Where-Object { $existingIds -notcontains $_.Id }) | ForEach-Object { Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue }
    }
}
