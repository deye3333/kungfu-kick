# batch AF5: copies the Studio captures to concept\af5 as PNG under the names of the brief.
Add-Type -AssemblyName System.Drawing
$src = "C:\Users\conta\.claude\projects\F--Frogloria\25803040-02d0-457f-88e2-4a638eb7a91f\tool-results"
$dst = "F:\KungfuKick\concept\af5"
New-Item -ItemType Directory -Force $dst | Out-Null
$map = @{
	"af5_contact" = "1796224560903-1j32vv"; "af5_launch_1" = "1796224572959-g7jvbx"; "af5_launch_2" = "1796224579299-pdd0oh"
	"af5_launch_3" = "1796224586099-xjw72x"; "af5_blend" = "1796224607460-2prruo"; "af5_chase" = "1796224619615-5jliqu"
	"af5_trail_chase" = "1796224619615-5jliqu"; "trail_dive" = "1796224627433-gca5v0"; "af5_land" = "1796224637815-s7ctg8"
}
foreach ($k in $map.Keys) {
	$f = Join-Path $src ("mcp-Roblox_Studio-blob-" + $map[$k] + ".jpg")
	if (Test-Path $f) {
		$img = [System.Drawing.Image]::FromFile($f)
		$img.Save((Join-Path $dst ($k + ".png")), [System.Drawing.Imaging.ImageFormat]::Png)
		"$k $($img.Width)x$($img.Height)"
		$img.Dispose()
	} else { "MISSING $k" }
}
(Get-ChildItem $dst -Filter *.png | Measure-Object).Count
