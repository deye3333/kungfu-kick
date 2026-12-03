# Type-check src with luau-lsp (the same checker Studio's Script Analysis uses, run from the command line).
#   powershell -ExecutionPolicy Bypass -File tools/typecheck.ps1            check all of src
#   powershell -ExecutionPolicy Bypass -File tools/typecheck.ps1 src/server check one folder or file
# First run downloads the Roblox type definitions into .luau-defs/ (gitignored); later runs reuse them.
# Writes sourcemap.json (gitignored) so require(script.Parent.X) and ReplicatedStorage.KKE.X resolve.
param([string[]]$Paths = @("src"))
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$bin = Join-Path $env:USERPROFILE ".rokit\bin"

$defs = Join-Path $root ".luau-defs"
$globalTypes = Join-Path $defs "globalTypes.d.luau"
if (-not (Test-Path $globalTypes)) {
	New-Item -ItemType Directory -Force $defs | Out-Null
	$url = "https://raw.githubusercontent.com/JohnnyMorganz/luau-lsp/main/scripts/globalTypes.d.luau"
	Write-Host "Downloading Roblox type definitions from $url"
	Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $globalTypes
}

& (Join-Path $bin "rojo.exe") sourcemap default.project.json --output sourcemap.json
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

& (Join-Path $bin "luau-lsp.exe") analyze `
	--platform=roblox `
	--sourcemap=sourcemap.json `
	"--definitions=@roblox=$globalTypes" `
	--ignore="Packages/**" --ignore="ServerPackages/**" `
	@Paths
exit $LASTEXITCODE
