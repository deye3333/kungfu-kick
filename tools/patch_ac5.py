# One-off patch for batch AC5 (mark posts and the lane banks; scenery pool cap). Prints NOT FOUND for any miss.
import io, os

ROOT = r"F:\KungfuKick"


def patch(rel, pairs):
    path = os.path.join(ROOT, rel)
    with io.open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    for tag, old, new in pairs:
        if old not in text:
            print("NOT FOUND", rel, tag)
            continue
        text = text.replace(old, new)
    with io.open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


patch(r"src\client\Lane.lua", [
    ("post", "\t\tlocal o = MapKit.at(centerX + side * (if n == COUNT then 64 else 55), rz)\n",
     "\t\t-- batch AC5 (lane banks): the mark posts (10.4 wide) are set into the bank slope, their lane-side face just clear of the lane edge;\n"
     "\t\t-- the two big posts of The Wall stand on top of the bank. Only the look moves: the mark distances are untouched.\n"
     "\t\tlocal o = if n == COUNT then MapKit.at(centerX + side * 64, rz, 0, BANK) else MapKit.at(centerX + side * 57.5, rz)\n"),
    ("req", "local function label(n: number): string", "local BANK = require(KKE:WaitForChild(\"MapV2\")).BankHeight\n\nlocal function label(n: number): string"),
])

patch(r"src\client\ZoneScenery.lua", [
    ("cap", "local function give(name: string, m: Model)\n\tm:PivotTo(HIDE)\n\tpool[name] = pool[name] or {}\n\ttable.insert(pool[name], m)\nend",
     "-- POOL CAP (batch AC5): a returned prop is kept only while its pool is short; when the ball enters a new zone the props of zones that are\n"
     "-- not the current one or its neighbours are destroyed. Flags and lamps are shared by every zone and always stay.\n"
     "local KEEP_PER_PROP = 2\n"
     "local function isProp(name: string): boolean\n"
     "\treturn string.match(name, \"^Z%d\") ~= nil\n"
     "end\n\n"
     "local function give(name: string, m: Model)\n"
     "\tlocal list = pool[name]\n"
     "\tif not list then\n"
     "\t\tlist = {}\n"
     "\t\tpool[name] = list\n"
     "\tend\n"
     "\tif isProp(name) and #list >= KEEP_PER_PROP then\n"
     "\t\tm:Destroy()\n"
     "\t\treturn\n"
     "\tend\n"
     "\tm:PivotTo(HIDE)\n"
     "\ttable.insert(list, m)\n"
     "end\n\n"
     "local function trimPool(zone: number)\n"
     "\tlocal keep: { [string]: boolean } = {}\n"
     "\tfor z = zone - 1, zone + 1 do\n"
     "\t\tlocal info = ZoneData.Zones[z]\n"
     "\t\tif info then\n"
     "\t\t\tfor _, name in ipairs(info.props) do\n"
     "\t\t\t\tkeep[name] = true\n"
     "\t\t\tend\n"
     "\t\tend\n"
     "\tend\n"
     "\tfor name, list in pairs(pool) do\n"
     "\t\tif isProp(name) and not keep[name] then\n"
     "\t\t\tfor _, m in ipairs(list) do\n"
     "\t\t\t\tm:Destroy()\n"
     "\t\t\tend\n"
     "\t\t\ttable.clear(list)\n"
     "\t\tend\n"
     "\tend\n"
     "end"),
    ("trim", "\tif zone > lastZone and ZoneScenery.onEnter then\n\t\tZoneScenery.onEnter(zone)\n\tend\n\tlastZone = zone\n",
     "\tif zone > lastZone and ZoneScenery.onEnter then\n\t\tZoneScenery.onEnter(zone)\n\tend\n\tif zone ~= lastZone then\n\t\ttrimPool(zone)\n\tend\n\tlastZone = zone\n"),
])
print("patched")
