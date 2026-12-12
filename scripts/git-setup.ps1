<#
.SYNOPSIS
    Initialize and commit the WYT_Notes notes vault.
.DESCRIPTION
    位置：scripts/git-setup.ps1 —— 仓库根目录取其父目录（$PSScriptRoot 的上一级）。
    First run: create the repository if needed and make the initial commit.
    Later runs: stage and commit the current workspace changes.
    The script is safe to run repeatedly and will not disturb existing history.
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\scripts\git-setup.ps1
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\scripts\git-setup.ps1 -Message "add: Chapter 15 notes"
#>
#Requires -Version 5.1
[CmdletBinding()]
param(
    [string]$Message
)

$ErrorActionPreference = 'Stop'
if (Test-Path variable:PSNativeCommandUseErrorActionPreference) {
    $PSNativeCommandUseErrorActionPreference = $false
}

$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $RepoRoot

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw 'git not found in PATH. Install Git for Windows first.'
}

if (-not (Test-Path -LiteralPath (Join-Path $RepoRoot '.git'))) {
    Write-Host '>> git init'
    git init | Out-Host
}

$head = git rev-parse --verify --quiet HEAD 2>$null
$isFirstCommit = [string]::IsNullOrWhiteSpace($head)

if ($isFirstCommit) {
    git symbolic-ref HEAD refs/heads/main
}

if (-not (git config --get user.name)) {
    git config user.name 'WYT_Notes'
}
if (-not (git config --get user.email)) {
    git config user.email 'wyt_notes@localhost'
}

Write-Host '>> git add -A'
git add -A | Out-Host

$staged = git diff --cached --name-only
if ([string]::IsNullOrWhiteSpace($staged)) {
    Write-Host 'Nothing to commit - working tree clean.' -ForegroundColor Yellow
}
else {
    if (-not $Message) {
        $Message = if ($isFirstCommit) { 'chore: initial commit of WYT_Notes notes vault' }
        else { 'chore: update notes' }
    }
    git commit -m $Message | Out-Host
}

Write-Host ''
Write-Host '>> recent history'
git --no-pager log --oneline --decorate -5
Write-Host ''
git --no-pager status --short --branch
