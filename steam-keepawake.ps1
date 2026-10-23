<#
.SYNOPSIS
    在 Steam 下载期间保持系统唤醒：允许熄屏，但阻止睡眠与合盖休眠。

.DESCRIPTION
    通过 SetThreadExecutionState(ES_SYSTEM_REQUIRED) 持有电源请求。只要本脚本存活，
    系统就不会因闲置或合盖而进入睡眠；屏幕仍按电源计划熄滅。
    脚本每 PollSeconds 秒采样一次 Steam 进程的 IO Data Bytes/sec；
    若连续 IdleMinutes 分钟低于阈值，判定下载已结束，自动释放请求并退出。

.PARAMETER ProcessName
    监视的进程名，默认 steam。

.PARAMETER IdleMinutes
    无下载流量多少分钟后自动退出，默认 5。

.PARAMETER PollSeconds
    采样间隔秒数，默认 30。

.PARAMETER ThresholdMBps
    视为「正在下载」的流量下限（MB/s），默认 0.05。

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\steam-keepawake.ps1

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\steam-keepawake.ps1 -IdleMinutes 10

.NOTES
    退出方式：Ctrl+C 或关闭窗口；脚本退出时自动撤销电源请求。
#>
param(
    [string]$ProcessName = 'steam',
    [int]$IdleMinutes = 5,
    [int]$PollSeconds = 30,
    [double]$ThresholdMBps = 0.05
)

Add-Type -Namespace Win32 -Name Power -MemberDefinition @'
[System.Runtime.InteropServices.DllImport("kernel32.dll", SetLastError = true)]
public static extern uint SetThreadExecutionState(uint esFlags);
'@

$ES_CONTINUOUS        = [uint64]2147483648   # 0x80000000
$ES_SYSTEM_REQUIRED   = [uint64]1            # 0x00000001
$ES_AWAYMODE_REQUIRED = [uint64]64           # 0x00000040

function Set-KeepAwake {
    param([bool]$Enabled)

    $flags = $ES_CONTINUOUS
    if ($Enabled) {
        $flags = $flags -bor $ES_SYSTEM_REQUIRED -bor $ES_AWAYMODE_REQUIRED
    }
    [void][Win32.Power]::SetThreadExecutionState([uint32]$flags)
}

function Get-ProcessIoMBps {
    param([string]$Name)

    try {
        $sample = Get-Counter "\Process($Name)\IO Data Bytes/sec" -SampleInterval 1 -MaxSamples 1 -ErrorAction Stop
        return [math]::Round($sample.CounterSamples[0].CookedValue / 1MB, 3)
    }
    catch {
        return -1
    }
}

function Write-Log {
    param([string]$Message)
    Write-Host ("[{0}] {1}" -f (Get-Date -Format 'HH:mm:ss'), $Message)
}

$active = $false
$idleSeconds = 0

try {
    while ($true) {
        if (-not (Get-Process -Name $ProcessName -ErrorAction SilentlyContinue)) {
            Write-Log "$ProcessName 未运行，结束监视。"
            break
        }

        $mbps = Get-ProcessIoMBps -Name $ProcessName

        if ($mbps -lt 0) {
            Write-Log "$ProcessName 进程已消失，结束监视。"
            break
        }

        if ($mbps -ge $ThresholdMBps) {
            $idleSeconds = 0
            if (-not $active) {
                Set-KeepAwake -Enabled $true
                $active = $true
                Write-Log "检测到下载流量 ${mbps} MB/s：已锁定唤醒状态。"
            }
        }
        else {
            $idleSeconds += $PollSeconds
            if ($active) {
                Write-Log "当前流量 ${mbps} MB/s，已闲置 $([int]($idleSeconds / 60)) 分钟。"
            }
            if ($idleSeconds -ge ($IdleMinutes * 60)) {
                Set-KeepAwake -Enabled $false
                $active = $false
                Write-Log "连续 $IdleMinutes 分钟无下载流量：已释放唤醒锁，退出。"
                break
            }
        }

        Start-Sleep -Seconds $PollSeconds
    }
}
finally {
    if ($active) {
        Set-KeepAwake -Enabled $false
    }
    Write-Log "已退出，唤醒锁状态：释放。"
}
