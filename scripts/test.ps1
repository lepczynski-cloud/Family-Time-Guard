$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 -m unittest discover -s tests -v
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    & python -m unittest discover -s tests -v
} else {
    throw "Python 3 was not found."
}
