param(
    [int]$Port = 18765
)

$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $PSScriptRoot
$env:PYTHONPATH = "$project;$project\third_party\opencv_4_13"
& python -m atlas_lab.server --root $project --port $Port
