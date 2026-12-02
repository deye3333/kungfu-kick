# Gom các file trong F:\KungfuKick\src thành một file model (.rbxmx) để Studio nạp bằng game:GetObjects,
# thay cho việc dán tay từng script. Mỗi file thành một ModuleScript tên là đường dẫn tương đối ("client/UIStyle.lua").
# Cách dùng: powershell -File make_sync.ps1 client\UIStyle.lua client\PowerBar.lua ...   (không đối số = mọi file)
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Files)
$root = 'F:\KungfuKick\src'
$studio = Get-Process RobloxStudioBeta -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $studio) { Write-Output 'Studio chưa mở'; exit 1 }
$dir = Join-Path (Split-Path $studio.Path) 'content\kke_sync'
New-Item -ItemType Directory -Force $dir | Out-Null
if (-not $Files -or $Files.Count -eq 0) {
    $Files = Get-ChildItem $root -Recurse -File -Filter *.lua | ForEach-Object { $_.FullName.Substring($root.Length + 1) }
}
$sb = New-Object System.Text.StringBuilder
[void]$sb.Append('<roblox version="4">')
$i = 0
foreach ($rel in $Files) {
    $text = [IO.File]::ReadAllText((Join-Path $root $rel)).Replace("`r`n", "`n")
    $cdata = $text.Replace(']]>', ']]]]><![CDATA[>')
    $name = $rel.Replace('\', '/')
    [void]$sb.Append("<Item class=`"ModuleScript`" referent=`"RBX$i`"><Properties><string name=`"Name`">$name</string><ProtectedString name=`"Source`"><![CDATA[$cdata]]></ProtectedString></Properties></Item>")
    Write-Output ("{0}={1}" -f $name, [Text.Encoding]::UTF8.GetByteCount($text))
    $i++
}
[void]$sb.Append('</roblox>')
[IO.File]::WriteAllText((Join-Path $dir 'sync.rbxmx'), $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))
Write-Output "wrote $dir\sync.rbxmx"
