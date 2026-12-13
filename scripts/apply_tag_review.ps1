param(
    [string]$Source = "output\atlas_tag_review.json",
    [switch]$Apply
)

$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $PSScriptRoot
$env:PYTHONPATH = $project
$arguments = @("-m", "atlas_lab.apply_tag_review", (Join-Path $project $Source))
if ($Apply) { $arguments += "--apply" }
& python @arguments
if ($LASTEXITCODE -ne 0) { throw "ATLAS tag review command failed with exit code $LASTEXITCODE" }
