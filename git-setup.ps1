<#
.SYNOPSIS
    初始化并提交 WYT_Notes 笔记库。
.DESCRIPTION
    首次运行：建立版本库（若尚不存在）并完成 initial commit。
    之后运行：把工作区改动打包为一次提交。
    脚本可重复运行，不会破坏已有历史。
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\git-setup.ps1
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\git-setup.ps1 -Message "add: 第 15 章笔记"
#>
#Requires -Version 5.1
[CmdletBinding()]
param(
    # 自定义提交说明；留空时由脚本按「首次 / 后续」自动生成。
    [string]$Message
)

$ErrorActionPreference = 'Stop'
# PowerShell 7 上避免原生命令的非零退出码被当作异常抛出。
if (Test-Path variable:PSNativeCommandUseErrorActionPreference) {
    $PSNativeCommandUseErrorActionPreference = $false
}

# 提示：运行期输出与默认提交说明一律使用 ASCII，
# 以确保在 Windows PowerShell 5.1（按 ANSI 解码 UTF-8 源码）下不乱码。
Set-Location -LiteralPath $PSScriptRoot

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    throw 'git not found in PATH. Install Git for Windows first.'
}

if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot '.git'))) {
    Write-Host '>> git init'
    git init | Out-Host
}

# 空库判定：还没有任何提交。
$head = git rev-parse --verify --quiet HEAD 2>$null
$isFirstCommit = [string]::IsNullOrWhiteSpace($head)

# 统一主分支名为 main（仅在空库时改名，避免误动已有分支）。
if ($isFirstCommit) {
    git symbolic-ref HEAD refs/heads/main
}

# 提交者身份：仅在本库未配置时兜底，绝不触碰全局配置。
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
