# Register this PC as a GitHub Actions self-hosted runner.
#
# Run in an ADMIN PowerShell:
#   .\runner-setup.ps1 -Token <registration-token>
#
# The token comes from the repo and expires in about an hour. Re-issue with:
#   gh api -X POST repos/kashcmdd/browser-creation-research/actions/runners/registration-token --jq .token
#
# The runner runs as a Windows service, so builds work even when you are not
# logged in. This repository is public: keep workflows triggered only by
# workflow_dispatch/push (no untrusted pull_request workflows) before using a
# self-hosted runner, since jobs run with your Windows account's permissions.

param(
  [Parameter(Mandatory = $true)][string]$Token,
  [string]$RunnerDir = "C:\actions-runner",
  [string]$Repo = "https://github.com/kashcmdd/browser-creation-research",
  [string]$Version = "2.339.0"
)

$ErrorActionPreference = "Stop"

if (-not ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
  throw "Run this in an Administrator PowerShell."
}

New-Item -ItemType Directory -Force -Path $RunnerDir | Out-Null
Set-Location $RunnerDir

if (-not (Test-Path (Join-Path $RunnerDir "config.cmd"))) {
  $zip = Join-Path $RunnerDir "runner.zip"
  $url = "https://github.com/actions/runner/releases/download/v$Version/actions-runner-win-x64-$Version.zip"
  Write-Host "downloading $url"
  Invoke-WebRequest -Uri $url -OutFile $zip
  Expand-Archive -Path $zip -DestinationPath $RunnerDir -Force
}

Write-Host "configuring runner (will replace an existing registration)"
.\config.cmd --url $Repo --token $Token --labels self-hosted,windows,x64 --unattended --runasservice --replace

Write-Host ""
Write-Host "Done. Check it here:"
Write-Host "  https://github.com/kashcmdd/browser-creation-research/settings/actions/runners"
Write-Host ""
Write-Host "Then run the 'windows-local' workflow from the Actions tab."
