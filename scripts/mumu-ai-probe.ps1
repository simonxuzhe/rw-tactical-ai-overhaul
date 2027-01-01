param(
    [string]$Adb = 'D:\MuMu Player 12\nx_main\adb.exe',
    [string]$Device = '127.0.0.1:16384',
    [int]$Seconds = 20,
    [switch]$ClearLog,
    [switch]$CaptureScreen,
    [string]$ScreenOut = 'C:\Users\simon\.gemini\antigravity\brain\2d046c56-d4f8-4990-ba5f-6c2113079018\scratch\mumu_live_probe.png'
)

$ErrorActionPreference = 'Stop'

if ($ClearLog) {
    & $Adb -s $Device logcat -c
}

Write-Host "Probing Rusted Warfare AI in MuMu for ${Seconds}s..."
Start-Sleep -Seconds $Seconds

$logs = & $Adb -s $Device logcat -d -s RustedWarfare:V
$tacLines = @($logs | Where-Object { $_ -match '\[TAC-' })
$errLines = @($logs | Where-Object { $_ -match 'Error|Exception|WARNING|fail' })
$aiLines  = @($logs | Where-Object { $_ -match 'ai_debug|MissionEngine|triggerLog|Reload|loading' })

Write-Host "=== SUMMARY ==="
Write-Host "Total RustedWarfare lines: $(@($logs).Count)"
Write-Host "TAC telemetry events: $($tacLines.Count)"
if ($tacLines.Count -gt 0) {
    $tacLines | ForEach-Object {
        if ($_ -match '\[TAC-[A-Z\-]+\]') { $Matches[0] }
    } | Group-Object | Sort-Object Count -Descending | ForEach-Object {
        Write-Host ("  {0,-22} : {1}" -f $_.Name, $_.Count)
    }
}
Write-Host "Error/Warning lines: $($errLines.Count)"
$errLines | Select-Object -Last 10 | ForEach-Object { Write-Host "  $_" }

Write-Host "=== RECENT AI / ENGINE LOGS (last 20) ==="
$aiLines | Select-Object -Last 20 | ForEach-Object { Write-Host "  $_" }

if ($tacLines.Count -gt 0) {
    Write-Host "=== SAMPLE TAC EVENTS (last 10) ==="
    $tacLines | Select-Object -Last 10 | ForEach-Object { Write-Host "  $_" }
}

if ($CaptureScreen) {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $ScreenOut) | Out-Null
    & $Adb -s $Device shell screencap -p /sdcard/mumu_live_probe.png
    & $Adb -s $Device pull /sdcard/mumu_live_probe.png $ScreenOut
}
