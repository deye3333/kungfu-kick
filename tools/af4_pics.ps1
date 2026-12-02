# batch AF4: copies the Studio captures to concept\af4 as PNG under the names of the brief.
Add-Type -AssemblyName System.Drawing
$src = "C:\Users\conta\.claude\projects\F--Frogloria\25803040-02d0-457f-88e2-4a638eb7a91f\tool-results"
$dst = "F:\KungfuKick\concept\af4"
New-Item -ItemType Directory -Force $dst | Out-Null
$map = @{
	"chase_400_a" = "1796221065512-40jep2"; "chase_400_b" = "1796221074322-748dib"; "chase_400_c" = "1796221082957-wrzqwi"
	"chase_400_d" = "1796221090907-vli798"; "chase_400_e" = "1796221224251-3lyvn1"; "chase_400_f" = "1796221267166-zh7n1e"
	"trail_dive" = "1796220988995-oknhj1"; "squash_hard" = "1796221227087-3hriuj"; "squash_soft" = "1796221257800-2fq6yp"
	"ball_shadow" = "1796221486310-uqjzwc"; "gate_open" = "1796221486310-uqjzwc"; "side_115" = "1796221328799-blrv2w"
	"side_400" = "1796221403661-x1y9n6"; "side_1054" = "1796221453525-mli6a8"
}
foreach ($k in $map.Keys) {
	$f = Join-Path $src ("mcp-Roblox_Studio-blob-" + $map[$k] + ".jpg")
	if (Test-Path $f) {
		$img = [System.Drawing.Image]::FromFile($f)
		$img.Save((Join-Path $dst ($k + ".png")), [System.Drawing.Imaging.ImageFormat]::Png)
		$img.Dispose()
	} else { "MISSING $k" }
}
(Get-ChildItem $dst -Filter *.png | Measure-Object).Count
