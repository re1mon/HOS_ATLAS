param(
    [string]$ReferenceFolder = "reference_images",
    [int]$Limit = 0,
    [string]$Model = "qwen2.5vl:3b",
    [switch]$NoCache
)

$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $PSScriptRoot
$env:PYTHONPATH = "$project;$project\third_party\opencv_4_13"
$reference = Join-Path $project $ReferenceFolder
$output = Join-Path $project "output\vision_lab_current"

if (-not (Test-Path -LiteralPath $reference -PathType Container)) {
    throw "Reference folder was not found: $reference"
}

$visionParams = @{
    ReferenceFolder = $reference
    Model = $Model
    Output = $output
    Limit = $Limit
}
if ($NoCache) { $visionParams.NoCache = $true }
& (Join-Path $project "scripts\run_vision_lab.ps1") @visionParams
if ($LASTEXITCODE -ne 0) { throw "Vision Lab inference failed" }

& python -m atlas_lab.import_lab $output
& python -m atlas_lab.technical
& python -m atlas_lab.retag
& python -m atlas_lab.tag_export
& python -m atlas_lab.tagger_review
& python -m atlas_lab.tag_validation
& python -m atlas_lab.review_queue
& python -m atlas_lab.discovery
& python -m atlas_lab.discovery_lab
& python -m atlas_lab.inspector
& python -m atlas_lab.vision_lab_summary
& python -m atlas_lab.validation_hub
& python -m unittest discover -s tests -q

Write-Host "ATLAS tagging batch complete. Review output/ATLAS_VISION_LAB_SUMMARY.html"
