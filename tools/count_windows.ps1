param([string]$title = 'Rattlebox', [int]$seconds = 5, [int]$height = 1080)
# Reads the frame counter of `rb_gpu_host --counter` from what Windows itself shows, by copying a strip of the
# screen at the left edge of the WSLg window whose title contains $title. It saves nothing and looks at no
# other pixels than the top left corner of that window and the strip. Prints the new frames seen in each
# second and the torn reads. It puts that window on
# top while it measures, without giving it the focus.
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Text; using System.Runtime.InteropServices; using System.Collections.Generic;
public class V {
 public delegate bool P(IntPtr h, IntPtr l);
 [DllImport("user32.dll")] public static extern bool EnumWindows(P p, IntPtr l);
 [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
 [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 [DllImport("user32.dll")] public static extern int GetSystemMetrics(int i);
 [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int w, int ht, uint flags);
 [StructLayout(LayoutKind.Sequential)] public struct R { public int l,t,r,b; }
 public static List<IntPtr> All() { var a=new List<IntPtr>(); EnumWindows((h,l)=>{ if(IsWindowVisible(h)) a.Add(h); return true;}, IntPtr.Zero); return a; }
}
"@
[void][V]::SetProcessDPIAware()
$ids = @(Get-Process msrdc -ErrorAction SilentlyContinue | ForEach-Object Id)
$rect = $null
foreach ($h in [V]::All()) { $p=[uint32]0; [void][V]::GetWindowThreadProcessId($h,[ref]$p)
    if ($ids -contains [int]$p) { $s=New-Object Text.StringBuilder 200; [void][V]::GetWindowText($h,$s,200)
        if ($s.ToString().Contains($title)) { $rect=New-Object V+R; [void][V]::GetWindowRect($h,[ref]$rect); $game = $h } } }
if ($null -eq $rect) { "no WSLg window titled '$title'"; exit 2 }
# Keeps that one window above the others while it is measured: no move, no resize, no focus change.
[void][V]::SetWindowPos($game, [IntPtr](-1), 0, 0, 0, 0, 0x13)
Start-Sleep -Milliseconds 300
function Grab($x, $y, $w, $h) { $b = New-Object Drawing.Bitmap $w, $h; $g = [Drawing.Graphics]::FromImage($b); $g.CopyFromScreen($x, $y, 0, 0, $b.Size); $g.Dispose(); $b }
function Marker($c) { $c.R -gt 180 -and $c.G -lt 80 -and $c.B -gt 180 }
# The first magenta block near the window's top left is the counter's.
$x0 = [math]::Max($rect.l, 0); $y0 = [math]::Max($rect.t, 0)
$corner = Grab $x0 $y0 80 100
$at = $null
for ($y = 0; $y -lt 100 -and $null -eq $at; $y += 2) { for ($x = 0; $x -lt 80; $x += 2) { if (Marker $corner.GetPixel($x, $y)) { $at = @($x, $y); break } } }
if ($null -eq $at) { "no counter in the window (covered, or the host runs without --counter)"; exit 2 }
$x = $at[0]; while ($x -gt 0 -and (Marker $corner.GetPixel($x - 1, $at[1]))) { $x-- }
$y = $at[1]; while ($y -gt 0 -and (Marker $corner.GetPixel($x, $y - 1))) { $y-- }
$left = $x0 + $x; $top = $y0 + $y
# Only the counters that are on the screen.
$screen = [V]::GetSystemMetrics(79)
$tops = @(@(0, [int][math]::Floor($height / 2), ($height - 16)) | Where-Object { $top + $_ + 16 -le $screen })
$deep = $tops[-1] + 16
"counter at $left,$top on the screen; reading it at rows $($tops -join ', ') of a screen $screen high"
function Read-Number($b, $row) {
    if (-not (Marker $b.GetPixel(8, $row + 8))) { return -1 }
    $n = 0
    for ($bit = 0; $bit -lt 16; $bit++) { if ($b.GetPixel(($bit + 1) * 16 + 8, $row + 8).R -gt 127) { $n = $n -bor (1 -shl $bit) } }
    $n
}
$reads = 0; $torn = 0; $lost = 0; $seen = @{}
$watch = [Diagnostics.Stopwatch]::StartNew()
while ($watch.Elapsed.TotalSeconds -lt $seconds) {
    $b = Grab $left $top 288 $deep
    $second = [int][math]::Floor($watch.Elapsed.TotalSeconds)
    $found = @(foreach ($row in $tops) { Read-Number $b $row })
    $b.Dispose()
    if ($found -contains -1) { $lost++; continue }
    $reads++
    if (($found | Select-Object -Unique | Measure-Object).Count -gt 1) { $torn++ }
    if (-not $seen.ContainsKey($second)) { $seen[$second] = @{} }
    $seen[$second][$found[0]] = 1
}
$each = @(for ($s = 0; $s -lt $seconds; $s++) { if ($seen.ContainsKey($s)) { $seen[$s].Count } else { 0 } })
[void][V]::SetWindowPos($game, [IntPtr](-2), 0, 0, 0, 0, 0x13)
"reads $reads in $seconds s, torn $torn, without a counter $lost, new frames each second [$($each -join ', ')]"
