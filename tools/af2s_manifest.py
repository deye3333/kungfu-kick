# AF2s: the listening page ships the manifest with the ORIGINAL (Vietnamese) names; the game source uses the English names
# (sp_force.., cats "Kick", "Wall"..) since the v3 rename. This script keeps the English manifest of the game and adds only what is new
# in the page's manifest (pack_impact and its 3 sounds), numbers copied as they are. The page's file stays beside it, untouched:
#   audio\manifest_source_af2s.json (SHA-256 226737b7...8049), audio\manifest_before_af2s.json (the manifest before this batch).
import json

A = "F:\\KungfuKick\\audio\\"
old = json.load(open(A + "manifest_before_af2s.json", encoding="utf-8"))
src = json.load(open(A + "manifest_source_af2s.json", encoding="utf-8"))

NUM = ("pack", "start", "end", "dur", "vol", "pitchVar", "target", "lkf")
ko, ks = list(old["sounds"]), list(src["sounds"])
assert len(ko) == 54 and len(ks) == 57 and ks[54:] == ["impact_l3", "impact_l4", "impact_l5"]
for a, b in zip(ko, ks):  # the 54 old sounds: same order, same numbers
    for f in NUM:
        assert old["sounds"][a][f] == src["sounds"][b][f], (a, b, f)
for k in old["packs"]:
    assert old["packs"][k] == src["packs"][k], k
for k in old["loops"]:
    for f in ("dur", "vol", "target", "lkf"):
        assert old["loops"][k][f] == src["loops"][k][f], (k, f)
assert old["coinSteps"] == src["coinSteps"] and old["chimeSteps"] == src["chimeSteps"]

TEXT = {
    "impact_l3": ("Ground impact level 3", "The ball digs in, the brick floor cracks open (replaces the borrowed crack_brick)"),
    "impact_l4": ("Ground impact level 4", "Crater blast, two rings of bricks fly (replaces the borrowed break_brick)"),
    "impact_l5": ("Ground impact level 5", "Heaven strike: brick pillars, energy column, flash (replaces the borrowed boss_break); also every secret shot"),
}
out = old
if "Impact" not in out["cats"]:
    out["cats"].insert(2, "Impact")
for name in ks[54:]:
    s = dict(src["sounds"][name])
    s["cat"] = "Impact"
    s["label"], s["when"] = TEXT[name]
    out["sounds"][name] = s
out["packs"]["pack_impact"] = src["packs"]["pack_impact"]
json.dump(out, open(A + "manifest.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)

assets = json.load(open(A + "assets.json", encoding="utf-8"))
assets["pack_impact"] = 115817601523978
json.dump(assets, open(A + "assets.json", "w", encoding="utf-8", newline="\n"), indent=1)
print("ok", len(out["sounds"]), "sounds", list(out["packs"]))
