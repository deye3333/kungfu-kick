# Tu ve bo icon UI cua Kungfu Kick (khong lay tu mang hay game khac): hinh trang, vien muc toi, nen trong suot, 256 x 256.
# Chay: powershell -File make_icons.ps1   ->  F:\KungfuKick\ui_assets\icon_<ten>.png
Add-Type -AssemblyName System.Drawing
$out = 'F:\KungfuKick\ui_assets'
New-Item -ItemType Directory -Force $out | Out-Null
$S = 256
$ink = [Drawing.Color]::FromArgb(255, 27, 31, 42)
$white = [Drawing.Color]::FromArgb(255, 255, 255, 255)
$soft = [Drawing.Color]::FromArgb(255, 214, 224, 238)

function New-Icon([string]$name, [scriptblock]$draw) {
    $bmp = New-Object Drawing.Bitmap($S, $S, [Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = 'AntiAlias'
    $g.Clear([Drawing.Color]::Transparent)
    & $draw $g
    $g.Dispose()
    $bmp.Save((Join-Path $out "icon_$name.png"), [Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    "icon_$name.png"
}
function Pen([Drawing.Color]$c, [single]$w) { $p = New-Object Drawing.Pen($c, $w); $p.LineJoin = 'Round'; $p.StartCap = 'Round'; $p.EndCap = 'Round'; $p }
function Brush([Drawing.Color]$c) { New-Object Drawing.SolidBrush($c) }
function Pts([single[]]$xy) { $l = @(); for ($i = 0; $i -lt $xy.Count; $i += 2) { $l += New-Object Drawing.PointF($xy[$i], $xy[$i + 1]) }; , [Drawing.PointF[]]$l }
# to hinh kin: vien muc day + ruot trang
function Fill-Poly($g, [single[]]$xy, [Drawing.Color]$c) { $p = Pts $xy; $g.DrawPolygon((Pen $ink 22), $p); $g.FillPolygon((Brush $c), $p) }
function Fill-Ellipse($g, $x, $y, $w, $h, [Drawing.Color]$c) { $g.DrawEllipse((Pen $ink 22), $x, $y, $w, $h); $g.FillEllipse((Brush $c), $x, $y, $w, $h) }
function Fill-Round($g, $x, $y, $w, $h, $r, [Drawing.Color]$c) {
    $path = New-Object Drawing.Drawing2D.GraphicsPath
    $d = 2 * $r
    $path.AddArc($x, $y, $d, $d, 180, 90); $path.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
    $path.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90); $path.AddArc($x, $y + $h - $d, $d, $d, 90, 90); $path.CloseFigure()
    $g.DrawPath((Pen $ink 22), $path); $g.FillPath((Brush $c), $path)
}
function Stroke($g, [single[]]$xy, [single]$w, [Drawing.Color]$c) { $p = Pts $xy; $g.DrawLines((Pen $ink ($w + 20)), $p); $g.DrawLines((Pen $c $w), $p) }

# So tay: quyen sach mo
New-Icon 'book' { param($g)
    Fill-Poly $g @(128, 70, 40, 50, 40, 196, 128, 216) $white
    Fill-Poly $g @(128, 70, 216, 50, 216, 196, 128, 216) $soft
    $g.DrawLine((Pen $ink 8), 62, 96, 108, 106); $g.DrawLine((Pen $ink 8), 62, 130, 108, 140); $g.DrawLine((Pen $ink 8), 62, 164, 108, 174)
}
# Cua hang: tui mua do co quai
New-Icon 'shop' { param($g)
    $g.DrawArc((Pen $ink 30), 88, 28, 80, 96, 180, 180); $g.DrawArc((Pen $white 12), 88, 28, 80, 96, 180, 180)
    Fill-Poly $g @(52, 88, 204, 88, 220, 222, 36, 222) $white
    $g.FillEllipse((Brush $ink), 90, 106, 18, 18); $g.FillEllipse((Brush $ink), 148, 106, 18, 18)
}
# Cau thu: ba nguoi
New-Icon 'team' { param($g)
    Fill-Ellipse $g 34 78 52 52 $soft; Fill-Round $g 22 140 76 78 26 $soft
    Fill-Ellipse $g 170 78 52 52 $soft; Fill-Round $g 158 140 76 78 26 $soft
    Fill-Ellipse $g 96 44 64 64 $white; Fill-Round $g 80 118 96 106 32 $white
}
# Cash: dong xu co chu $
New-Icon 'cash' { param($g)
    Fill-Ellipse $g 34 34 188 188 $white
    $g.DrawEllipse((Pen $ink 8), 58, 58, 140, 140)
    $f = New-Object Drawing.Font('Arial', 96, [Drawing.FontStyle]::Bold, [Drawing.GraphicsUnit]::Pixel)
    $sf = New-Object Drawing.StringFormat; $sf.Alignment = 'Center'; $sf.LineAlignment = 'Center'
    $g.DrawString('$', $f, (Brush $ink), (New-Object Drawing.RectangleF(0, 6, 256, 256)), $sf)
}
# Luc sut: tia set
New-Icon 'power' { param($g) Fill-Poly $g @(150, 24, 60, 142, 118, 142, 96, 232, 198, 104, 136, 104) $white }
# May man: co bon la
New-Icon 'luck' { param($g)
    Stroke $g @(128, 150, 150, 230) 12 $soft
    Fill-Ellipse $g 56 40 84 84 $white; Fill-Ellipse $g 116 40 84 84 $white
    Fill-Ellipse $g 56 100 84 84 $white; Fill-Ellipse $g 116 100 84 84 $white
    $g.FillEllipse((Brush $white), 96, 80, 64, 64)
}
# Xuyen pha: mui ten xuyen qua buc tuong
New-Icon 'pierce' { param($g)
    Fill-Round $g 108 30 40 196 10 $soft
    Fill-Poly $g @(24, 110, 150, 110, 150, 76, 234, 128, 150, 180, 150, 146, 24, 146) $white
}
# Huan luyen: qua ta
New-Icon 'train' { param($g)
    Fill-Round $g 74 112 108 32 8 $soft
    Fill-Round $g 26 62 44 132 14 $white; Fill-Round $g 186 62 44 132 14 $white
    Fill-Round $g 60 84 30 88 10 $white; Fill-Round $g 166 84 30 88 10 $white
}
# Khoa
New-Icon 'lock' { param($g)
    $g.DrawArc((Pen $ink 44), 78, 30, 100, 130, 180, 180); $g.DrawArc((Pen $white 22), 78, 30, 100, 130, 180, 180)
    Fill-Round $g 50 106 156 122 22 $white
    $g.FillEllipse((Brush $ink), 110, 136, 36, 36); $g.FillRectangle((Brush $ink), 120, 160, 16, 40)
}
# Dong (X) va Them (+)
New-Icon 'close' { param($g) Stroke $g @(62, 62, 194, 194) 30 $white; Stroke $g @(194, 62, 62, 194) 30 $white }
New-Icon 'plus' { param($g) Stroke $g @(128, 48, 128, 208) 34 $white; Stroke $g @(48, 128, 208, 128) 34 $white }
# Bong
New-Icon 'ball' { param($g)
    Fill-Ellipse $g 30 30 196 196 $white
    $pent = Pts @(128, 88, 166, 116, 152, 160, 104, 160, 90, 116)
    $g.FillPolygon((Brush $ink), $pent)
    $pen = Pen $ink 10
    $g.DrawLine($pen, 128, 88, 128, 36); $g.DrawLine($pen, 166, 116, 216, 100); $g.DrawLine($pen, 152, 160, 182, 204)
    $g.DrawLine($pen, 104, 160, 74, 204); $g.DrawLine($pen, 90, 116, 40, 100)
}
