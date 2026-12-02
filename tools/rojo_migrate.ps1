# MỘT LẦN DUY NHẤT: đổi tên 2 script chính sang chuẩn Rojo để Rojo hiểu KKEClient / KKEServer là Script có con.
#   src\client\KKEClient.client.lua -> src\client\init.client.lua
#   src\server\KKEServer.server.lua -> src\server\init.server.lua
# Sau khi chạy: dùng Rojo (rojo serve + plugin) thay cho make_sync.ps1 / SyncAll.lua (hai file đó không còn dùng được).
# Chỉ chạy khi không còn thread nào đang sync bằng make_sync.ps1.
Set-Location F:\KungfuKick
git mv src\client\KKEClient.client.lua src\client\init.client.lua
git mv src\server\KKEServer.server.lua src\server\init.server.lua
Write-Output 'Xong. Bật Rojo: xem docs\ROJO.md'
