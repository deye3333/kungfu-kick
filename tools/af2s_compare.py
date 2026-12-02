# AF2s check: old manifest (manifest_before_af2s.json) versus the new one; old SoundData versus the new one (54 old sounds unchanged).
import json, re, sys

A = "F:\\KungfuKick\\audio\\"
o = json.load(open(A + "manifest_before_af2s.json", encoding="utf-8"))
n = json.load(open(A + "manifest.json", encoding="utf-8"))
print(len(o["sounds"]), len(n["sounds"]))
print("cats old", ascii(o["cats"]))
print("cats new", ascii(n["cats"]))
ko = list(o["sounds"])
kn = list(n["sounds"])
print("only old", [k for k in ko if k not in n["sounds"]])
print("only new", [k for k in kn if k not in o["sounds"]])
d = 0
for a, b in zip(ko, kn[: len(ko)]):
    x, y = o["sounds"][a], n["sounds"][b]
    for f in ("pack", "start", "end", "dur", "vol", "pitchVar"):
        if x[f] != y[f]:
            d += 1
            print("DIFF", a, b, f, x[f], y[f])
print("diffs", d, "loops same", o["loops"] == n["loops"], "keys", list(o), list(n))
print({k: (o["packs"].get(k), n["packs"][k]) for k in n["packs"]})

if len(sys.argv) > 1:  # compare two SoundData files line by line for the Sounds table
    def rows(p):
        out = {}
        for line in open(p, encoding="utf-8"):
            m = re.match(r"\t(\w+) = \{ pack = (.*) \},", line)
            if m:
                out[m.group(1)] = m.group(2)
        return out
    a, b = rows(sys.argv[1]), rows(sys.argv[2])
    bad = [k for k in a if a[k] != b.get(k)]
    print("SoundData rows old", len(a), "new", len(b), "changed or missing", bad, "added", [k for k in b if k not in a])
