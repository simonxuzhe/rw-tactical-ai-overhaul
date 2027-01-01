param(
    [int]$TacticalTeamId = 1,
    [switch]$PushToMuMu,
    [string]$Adb = 'D:\MuMu Player 12\nx_main\adb.exe',
    [string]$Device = '127.0.0.1:16384',
    [string]$InternalUnitsDir = '/sdcard/Android/data/com.corrodinggames.rts/files/units'
)

$ErrorActionPreference = 'Stop'
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

$repoRoot = Split-Path -Parent $PSScriptRoot
$modDir = Join-Path $repoRoot 'mod'
$distDir = Join-Path $repoRoot 'dist'
$stageDir = Join-Path $distDir 'ab_bench_stage'
$rwmodPath = Join-Path $distDir 'rw-tactical-ai-ab-bench.rwmod'

New-Item -ItemType Directory -Force -Path $distDir | Out-Null
if (Test-Path $stageDir) { Remove-Item -Recurse -Force $stageDir }
if (Test-Path $rwmodPath) { Remove-Item -Force $rwmodPath }

Copy-Item -Recurse -Force $modDir $stageDir

# 1. Update staged mod-info.txt
$modInfo = @"
[mod]
title: Tactical AI Overhaul [A/B Bench - Team$TacticalTeamId vs Vanilla]
description: Fair A/B benchmark build: only AI with teamId=$TacticalTeamId uses Tactical AI logic; all other AI teams run pure vanilla behavior.
minVersion: v1.15
tags: ai, benchmark, testing
"@
[System.IO.File]::WriteAllText((Join-Path $stageDir 'mod-info.txt'), $modInfo, $utf8NoBom)

# 2. Gate all dynamic AI logic to $TacticalTeamId and strip static [ai] sections
$stageFiles = Get-ChildItem -Path $stageDir -Recurse -File | Where-Object { $_.Extension -in @('.template', '.ini') }
foreach ($f in $stageFiles) {
    $lines = Get-Content $f.FullName
    $out = New-Object System.Collections.Generic.List[string]
    $inAiSection = $false
    $currentSection = ''

    foreach ($raw in $lines) {
        $trimmed = $raw.Trim()

        if ($trimmed -match '^\[([^\]]+)\]$') {
            $currentSection = $Matches[1].Trim()
            if ($f.Extension -eq '.ini' -and $currentSection -eq 'ai') {
                $inAiSection = $true
                continue
            } else {
                $inAiSection = $false
            }
        }

        if ($inAiSection) { continue }

        $line = $raw
        if ($line.Contains('self.isControlledByAI()') -and -not $line.Contains('self.teamId()')) {
            $line = $line.Replace('self.isControlledByAI()', "(self.isControlledByAI() and self.teamId() == $TacticalTeamId)")
        }

        if ($line -match '^((?:action_\d+_)?(?:ai_isHighPriority|ai_isDisabled)):\s*if\s+(.+)$' -and -not $line.Contains('self.teamId()')) {
            $k = $Matches[1]
            $expr = $Matches[2].Trim()
            $line = "${k}: if self.teamId() == $TacticalTeamId and ($expr)"
        }

        $out.Add($line)
    }

    $content = ($out -join "`n") + "`n"
    [System.IO.File]::WriteAllText($f.FullName, $content, $utf8NoBom)
}

# 3. Append one-time confirmation banner on staged extractor_t1.ini
$extPath = Join-Path $stageDir 'units\economy\extractor_t1.ini'
$banner = @"

[hiddenAction_tacAbBanner]
autoTrigger: if self.isControlledByAI() and self.teamId() == $TacticalTeamId and not self.hasFlag(id=29)
addResources: setFlag=29
showMessageToAllPlayers: [A/B Bench] Tactical AI ACTIVE on TeamId=%{self.teamId()} (Other AI = Pure Vanilla)
"@
[System.IO.File]::AppendAllText($extPath, $banner, $utf8NoBom)

# 4. Pack forward-slash .rwmod ZIP
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$zip = [System.IO.Compression.ZipFile]::Open($rwmodPath, [System.IO.Compression.ZipArchiveMode]::Create)
try {
    $files = Get-ChildItem -Path $stageDir -Recurse -File
    foreach ($file in $files) {
        $entryName = $file.FullName.Substring($stageDir.Length + 1).Replace('\', '/')
        [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $file.FullName, $entryName, [System.IO.Compression.CompressionLevel]::Optimal) | Out-Null
    }
} finally {
    $zip.Dispose()
}

$size = (Get-Item $rwmodPath).Length
Write-Host "Built A/B Bench (TeamId=$TacticalTeamId): $rwmodPath ($size bytes, $($files.Count) files)"

if ($PushToMuMu) {
    & $Adb connect $Device
    & $Adb -s $Device wait-for-device
    & $Adb -s $Device push $rwmodPath /sdcard/Download/rw-tactical-ai-ab-bench.rwmod
    & $Adb -s $Device shell "ls -lh /sdcard/Download/rw-tactical-ai-ab-bench.rwmod"
    if ($InternalUnitsDir -ne '') {
        $target = "$InternalUnitsDir/rw-tactical-ai-ab-bench.rwmod"
        & $Adb -s $Device push $rwmodPath $target
        & $Adb -s $Device shell "ls -lh $target"
    }
}
