import io

p = r"F:\KungfuKick\src\client\BallSim.lua"
s = io.open(p, encoding="utf-8", newline="").read()
a = "local function fireContact(info: any)\n"
if a not in s:
    a = a.replace("\n", "\r\n")
assert s.count(a) == 1
nl = "\r\n" if a.endswith("\r\n") else "\n"
b = a + (
    "\t-- dev check: the last contact as text (running count, kind, index, distance, vertical and horizontal speed)\n"
    "\tlocal seen = tonumber(string.match(tostring(workspace:GetAttribute(\"KKE_LastContact\") or \"\"), \"^%d+\")) or 0\n"
    "\tworkspace:SetAttribute(\n"
    "\t\t\"KKE_LastContact\",\n"
    "\t\t(\"%d %s#%d d=%.0f vy=%.0f vh=%.0f marks=%d %s\"):format(seen + 1, info.kind, info.index, info.distance, info.verticalSpeed, info.horizontalSpeed, info.marks, info.timing)\n"
    "\t)\n"
).replace("\n", nl)
io.open(p, "w", encoding="utf-8", newline="").write(s.replace(a, b))
print("ok")
