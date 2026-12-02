import io
def edit(p, pairs):
    t = io.open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in t
    t = t.replace("\r\n", "\n")
    for tag, old, new in pairs:
        if old not in t: print("NOT FOUND", tag); continue
        t = t.replace(old, new, 1)
    io.open(p, "w", encoding="utf-8", newline="").write(t.replace("\n", "\r\n") if crlf else t)
R = "F:\\KungfuKick\\src\\"
edit(R + "server\\KickSpots.lua", [("busy", "local isBusy: (Player) -> boolean = function()", "local isBusy: (Player) -> boolean = function(_player: Player)")])
edit(R + "client\\init.client.lua", [("fov",
 "\t\t\tif busy or kickPlaying or player:GetAttribute(\"Training\") == true then -- batch AE1: the training view has its own field of view\n\t\t\t\tfovOffSince = nil\n\t\t\telseif math.abs(workspace.CurrentCamera.FieldOfView - 70) > 0.5 then\n\t\t\t\tfovOffSince = fovOffSince or now\n\t\t\t\tif now - (fovOffSince :: number) > 1 then\n\t\t\t\t\tfovOffSince = nil\n\t\t\t\t\tresetCamera()\n\t\t\t\tend\n\t\t\telse\n\t\t\t\tfovOffSince = nil\n\t\t\tend\n",
 "\t\t\tlocal ownView = busy or kickPlaying or player:GetAttribute(\"Training\") == true -- batch AE1: the training view has its own field of view\n\t\t\tif not ownView and math.abs(workspace.CurrentCamera.FieldOfView - 70) > 0.5 then\n\t\t\t\tfovOffSince = fovOffSince or now\n\t\t\t\tif now - (fovOffSince :: number) > 1 then\n\t\t\t\t\tfovOffSince = nil\n\t\t\t\t\tresetCamera()\n\t\t\t\tend\n\t\t\telse\n\t\t\t\tfovOffSince = nil\n\t\t\tend\n")])
edit(R + "client\\TrainFeel.lua", [("s",
 "\t\tlocal s\n\t\tif UIMotion.reduced then\n\t\t\ts = 1\n\t\telseif t < 0.1 then\n\t\t\ts = 0.5 + 0.7 * (t / 0.1)\n\t\telseif t < 0.18 then\n\t\t\ts = 1.2 - 0.2 * ((t - 0.1) / 0.08)\n\t\telse\n\t\t\ts = 1\n\t\tend\n",
 "\t\tlocal s = 1\n\t\tif not UIMotion.reduced then\n\t\t\tif t < 0.1 then\n\t\t\t\ts = 0.5 + 0.7 * (t / 0.1)\n\t\t\telseif t < 0.18 then\n\t\t\t\ts = 1.2 - 0.2 * ((t - 0.1) / 0.08)\n\t\t\tend\n\t\tend\n")])
edit(R + "client\\TrainingSpot.lua", [("lerp", "cf = CFrame.identity:Lerp(cf, w)", "cf = CFrame.new():Lerp(cf, w)")])
print("ok")
