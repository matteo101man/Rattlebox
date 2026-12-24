param([string]$out)
# Saves each WSLg window that Windows shows as OUT-N.png and prints its mean brightness. It captures no other window.
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Text; using System.Runtime.InteropServices; using System.Collections.Generic;
public class W { 
 public delegate bool P(IntPtr h, IntPtr l);
 [DllImport("user32.dll")] public static extern bool EnumWindows(P p, IntPtr l);
 [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
 [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
 [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 [StructLayout(LayoutKind.Sequential)] public struct R { public int l,t,r,b; }
 public static List<IntPtr> All() { var a=new List<IntPtr>(); EnumWindows((h,l)=>{ if(IsWindowVisible(h)) a.Add(h); return true;}, IntPtr.Zero); return a; }
}
"@
[void][W]::SetProcessDPIAware()
$ids = @(Get-Process msrdc -ErrorAction SilentlyContinue | ForEach-Object Id)
$i=0
foreach ($h in [W]::All()) { $p=[uint32]0; [void][W]::GetWindowThreadProcessId($h,[ref]$p)
 if ($ids -contains [int]$p) { $s=New-Object Text.StringBuilder 200; [void][W]::GetWindowText($h,$s,200); $r=New-Object W+R; [void][W]::GetWindowRect($h,[ref]$r)
  $w=$r.r-$r.l; $ht=$r.b-$r.t; "window '$s' pos $($r.l),$($r.t) size ${w}x$ht"
  if ($w -gt 100 -and $ht -gt 100) { $b=New-Object Drawing.Bitmap $w,$ht; $g=[Drawing.Graphics]::FromImage($b); $dc=$g.GetHdc(); $ok=[W]::PrintWindow($h,$dc,2); $g.ReleaseHdc($dc)
   $n=0;$sum=0; for($y=60;$y -lt $ht-10;$y+=37){for($x=10;$x -lt $w-10;$x+=41){$c=$b.GetPixel($x,$y);$sum+=$c.R+$c.G+$c.B;$n++}}; "  printed $ok mean brightness $([math]::Round($sum/$n/3,1))"; $b.Save("$out-$i.png"); $i++ } } }
