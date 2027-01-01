param(
    [string]$Adb = 'D:\MuMu Player 12\nx_main\adb.exe',
    [string]$Device = '127.0.0.1:16384',
    [string]$InternalUnitsDir = '/sdcard/Android/data/com.corrodinggames.rts/files/units'
)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$modDir = Join-Path $repoRoot 'mod'
$distDir = Join-Path $repoRoot 'dist'
$rwmodPath = Join-Path $distDir 'rw-tactical-ai-overhaul.rwmod'

New-Item -ItemType Directory -Force -Path $distDir | Out-Null
if (Test-Path $rwmodPath) { Remove-Item -Force $rwmodPath }

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$zip = [System.IO.Compression.ZipFile]::Open($rwmodPath, [System.IO.Compression.ZipArchiveMode]::Create)
try {
    $files = Get-ChildItem -Path $modDir -Recurse -File
    foreach ($file in $files) {
        $entryName = $file.FullName.Substring($modDir.Length + 1).Replace('\', '/')
        [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $file.FullName, $entryName, [System.IO.Compression.CompressionLevel]::Optimal) | Out-Null
    }
} finally {
    $zip.Dispose()
}

$size = (Get-Item $rwmodPath).Length
Write-Host "Packed: $rwmodPath ($size bytes, $(($files).Count) files)"

& $Adb connect $Device
& $Adb -s $Device wait-for-device
& $Adb -s $Device push $rwmodPath /sdcard/Download/rw-tactical-ai-overhaul.rwmod
& $Adb -s $Device shell "ls -lh /sdcard/Download/rw-tactical-ai-overhaul.rwmod"

if ($InternalUnitsDir -ne '') {
    $target = "$InternalUnitsDir/rw-tactical-ai-overhaul.rwmod"
    & $Adb -s $Device push $rwmodPath $target
    & $Adb -s $Device shell "ls -lh $target"
}
