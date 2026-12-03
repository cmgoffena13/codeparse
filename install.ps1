# CodeParse installer for Windows (PowerShell).
#
#   irm https://raw.githubusercontent.com/cmgoffena13/codeparse/main/install.ps1 | iex
#
# Upgrade:   `codeparse update`, or re-run this command
# Uninstall: `codeparse uninstall`
#
# Environment:
#   CODEPARSE_BIN_DIR   install location (default: %LOCALAPPDATA%\codeparse)

$ErrorActionPreference = 'Stop'

$Repo = 'cmgoffena13/codeparse'
$BinDir = if ($env:CODEPARSE_BIN_DIR) { $env:CODEPARSE_BIN_DIR } else { Join-Path $env:LOCALAPPDATA 'codeparse' }
$ExeName = 'codeparse.exe'
$Dest = Join-Path $BinDir $ExeName
$asset = 'codeparse-windows-x86_64.zip'
$url = "https://github.com/$Repo/releases/latest/download/$asset"

Write-Host "Installing codeparse (windows-x86_64)..."

$tmp = Join-Path $env:TEMP ("codeparse-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
$zip = Join-Path $tmp $asset
try {
  Invoke-WebRequest -Uri $url -OutFile $zip
  $archive = Join-Path $PSHOME 'Modules\Microsoft.PowerShell.Archive\Microsoft.PowerShell.Archive.psd1'
  if (Test-Path -LiteralPath $archive) { Import-Module $archive -Force }
  Expand-Archive -Path $zip -DestinationPath $tmp -Force
  $staged = Join-Path $tmp $ExeName
  if (-not (Test-Path -LiteralPath $staged)) {
    throw "codeparse: zip did not contain $ExeName"
  }
  New-Item -ItemType Directory -Force -Path $BinDir | Out-Null
  if (Test-Path -LiteralPath $Dest) {
    $old = "$Dest.old"
    if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Force -ErrorAction SilentlyContinue }
    Move-Item -LiteralPath $Dest -Destination $old -Force
    try {
      Move-Item -LiteralPath $staged -Destination $Dest -Force
    } catch {
      Move-Item -LiteralPath $old -Destination $Dest -Force
      throw
    }
    Remove-Item -LiteralPath $old -Force -ErrorAction SilentlyContinue
  } else {
    Move-Item -LiteralPath $staged -Destination $Dest -Force
  }
} finally {
  Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
}

$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if (($userPath -split ';') -notcontains $BinDir) {
  [Environment]::SetEnvironmentVariable('Path', "$BinDir;$userPath", 'User')
  Write-Host "Added $BinDir to your PATH (restart your terminal to pick it up)."
}

Write-Host "Installed $Dest"
Write-Host "Done. Run: codeparse install"
