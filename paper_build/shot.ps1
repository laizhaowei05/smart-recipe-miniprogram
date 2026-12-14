Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Gui {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint dx, uint dy, uint d, IntPtr e);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
}
"@

$click = $env:GUI_CLICK
$out = $env:GUI_OUT
if (-not $out) { $out = "_sim.png" }
$wait = 1500
if ($env:GUI_WAIT) { $wait = [int]$env:GUI_WAIT }
$full = $env:GUI_FULL -eq "1"

$proc = Get-Process wechatdevtools | Where-Object { $_.MainWindowTitle -like "*miniprogram*" } | Select-Object -First 1
if ($proc) { [Gui]::SetForegroundWindow($proc.MainWindowHandle) | Out-Null; Start-Sleep -Milliseconds 300 }

if ($click) {
    foreach ($one in $click.Split(";")) {
        if (-not $one.Trim()) { continue }
        $parts = $one.Split(",")
        $x = [int]$parts[0]; $y = [int]$parts[1]
        [Gui]::SetCursorPos($x, $y) | Out-Null
        Start-Sleep -Milliseconds 250
        [Gui]::mouse_event(0x0002, 0, 0, 0, [IntPtr]::Zero)
        Start-Sleep -Milliseconds 90
        [Gui]::mouse_event(0x0004, 0, 0, 0, [IntPtr]::Zero)
        Start-Sleep -Milliseconds 500
    }
}

Start-Sleep -Milliseconds $wait

$screen = [System.Windows.Forms.SystemInformation]::VirtualScreen
$bmp = New-Object System.Drawing.Bitmap($screen.Width, $screen.Height)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($screen.Location, [System.Drawing.Point]::Empty, $bmp.Size)
$g.Dispose()
$bmp.Save((Join-Path $PWD $out), [System.Drawing.Imaging.ImageFormat]::Png)
if (-not $full) {
    $cropPath = Join-Path $PWD ($out -replace "\.png$", "_crop.png")
    $rect = New-Object System.Drawing.Rectangle(1000, 60, 440, 860)
    $c = $bmp.Clone($rect, $bmp.PixelFormat)
    $c.Save($cropPath, [System.Drawing.Imaging.ImageFormat]::Png)
    $c.Dispose()
}
$bmp.Dispose()
Write-Output ("saved " + $out)
