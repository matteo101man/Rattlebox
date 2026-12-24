param([string]$distro = 'Rattlebox')
# Corrects the slow "COPY MODE" of WSLg before a game starts. The launchers call this file.
# WSLg fails to open its shared memory if a distribution starts again while the WSL virtual machine still runs
# with no distribution in it (about one minute). A restart of WSL corrects it. This script restarts WSL only if
# no other distribution runs, because a restart stops all of them.
$env:WSL_UTF8 = 1
$log = '/mnt/wslg/weston.log'
function Get-Slow {
    foreach ($i in 1..20) {
        wsl.exe -d $distro -- grep -qE 'use_gfxredir' $log
        if ($LASTEXITCODE -eq 0) { break }
        Start-Sleep -Milliseconds 500
    }
    wsl.exe -d $distro -- grep -qF 'use_gfxredir = 0' $log
    return $LASTEXITCODE -eq 0
}
if (-not (Get-Slow)) { exit 0 }
$others = @(wsl.exe -l --running -q | ForEach-Object { $_.Trim() } | Where-Object { $_ -and $_ -ne $distro })
if ($others.Count -gt 0) {
    Write-Host "Windows will show few frames: WSLg is in copy mode. To correct this, close $($others -join ', '),"
    Write-Host 'run "wsl --shutdown", and start the game again.'
    exit 0
}
# One name in each call: wsl.exe gives the line to a shell, which would read a | as a pipe.
$busy = @(wsl.exe -d $distro -- pgrep rb_gpu_host) + @(wsl.exe -d $distro -- pgrep java)   # java: Bazel
if ($busy.Count -gt 0) { Write-Host 'WSLg is in copy mode. A build or a game runs, so WSL was not restarted.'; exit 0 }
Write-Host 'WSLg is in copy mode. Restarting WSL...'
wsl.exe --shutdown
Start-Sleep 2
if (Get-Slow) { Write-Host 'WSLg is still in copy mode. Windows will show few frames.' }
exit 0
