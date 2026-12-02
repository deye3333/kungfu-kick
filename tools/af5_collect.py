# batch AF5: collects the kick probe output from the Studio log (lines printed by the test harness: KPJSON|label|json and
# KPCSV|name|line) into concept\af5\probe_summary.json and concept\af5\<name>.csv, and prints a short table.
import glob, io, json, os, sys

logs = sorted(glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Roblox\logs\*Studio*.log")), key=os.path.getmtime)
out = r"F:\KungfuKick\concept\af5"
os.makedirs(out, exist_ok=True)
summary, csv, chunks = {}, {}, {}


def salvage(js):
    # a line cut by the log: keep the complete top-level entries, then read what is left of the cut one number by number
    import re
    depth, instr, cut, i = 0, False, 0, 0
    while i < len(js):
        c = js[i]
        if instr:
            if c == "\\":
                i += 1
            elif c == '"':
                instr = False
        elif c == '"':
            instr = True
        elif c in "{[":
            depth += 1
        elif c in "}]":
            depth -= 1
        elif c == "," and depth == 1:
            cut = i
        i += 1
    obj = json.loads(js[:cut] + "}")
    tail = js[cut + 1:]
    m = re.match(r'"(\w+)":\{', tail)
    if m:
        part = {}
        for k, v in re.findall(r'"(\w+)":(-?[\d.]+|true|false)(?=[,}])', tail[m.end() - 1:]):
            part[k] = json.loads(v)
        part["_cut"] = True
        obj[m.group(1)] = part
    obj["_truncatedInLog"] = True
    return obj
for path in logs[-3:]:
    for line in io.open(path, encoding="utf-8", errors="replace"):
        i = line.find("KPJSON|")
        if i >= 0:
            _, label, js = line[i:].rstrip("\r\n").split("|", 2)
            if js[:1] != "{":  # chunked: index|piece (the Studio log cuts long lines)
                idx, piece = js.split("|", 1)
                chunks.setdefault(label, {})[int(idx)] = piece
                continue
            try:
                summary[label] = json.loads(js)
            except Exception:
                summary[label] = salvage(js)
        i = line.find("KPCSV|")
        if i >= 0:
            _, name, row = line[i:].rstrip("\r\n").split("|", 2)
            if row.startswith("frame,"):
                csv[name] = []
            csv.setdefault(name, []).append(row)
for label, parts in chunks.items():
    try:
        summary[label] = json.loads("".join(parts[k] for k in sorted(parts)))
    except Exception as e:
        print("bad json", label, e)
io.open(os.path.join(out, "probe_summary.json"), "w", encoding="utf-8", newline="\n").write(json.dumps(summary, indent=1, sort_keys=True))
for name, rows in csv.items():
    io.open(os.path.join(out, "probe_%s.csv" % name), "w", encoding="utf-8", newline="\n").write("\n".join(rows) + "\n")
    print("csv", name, len(rows))
want = sys.argv[1] if len(sys.argv) > 1 else ""
for label in summary:
    s = summary[label]
    if want and want not in label or not ("b1" in s or "b2" in s or "b5" in s):
        continue
    b1, b2, b3, b4, b5, b6, b7, b8 = (s.get(k, {}) for k in ("b1", "b2", "b3", "b4", "b5", "b6", "b7", "b8"))
    print("== %s d %.0f %s v0 %s delay %s fps %s dt med/p95/max %s/%s/%s long %s" % (label, s.get("d", 0), s.get("tier"), s.get("v0"), s.get("delay"), b1.get("fps"), b1.get("dtMedMs"), b1.get("dtP95Ms"), b1.get("dtMaxMs"), b1.get("longFrames")))
    print("   B2 marker %s stop %s fx %s sound %s shake %s worst %s" % (b2.get("marker"), b2.get("stopBegin"), b2.get("footFx"), b2.get("kickSound"), b2.get("shake"), b2.get("worst")))
    print("   B3 flat %s step max/mean %s/%s off %s minDia %s toChase %ss" % (b3.get("footFlatFrames"), b3.get("launchStepMaxPct"), b3.get("launchStepMeanPct"), b3.get("offScreenBeforeChase"), b3.get("minDiameterBeforeChasePct"), b3.get("launchToChaseS")))
    print("   B4 frames %s blend %s pos %s rot %s cut %s" % (b4.get("framesReleaseToChase"), b4.get("blendFrames"), b4.get("maxPosStep"), b4.get("maxRotStepDeg"), b4.get("cut")))
    print("   B5 rot med/p95/max %s/%s/%s drot %s/%s/%s jerks %s jitter %s dist %s-%s off %s minDia %s" % (b5.get("rotMed"), b5.get("rotP95"), b5.get("rotMax"), b5.get("drotMed"), b5.get("drotP95"), b5.get("drotMax"), b5.get("jerks"), b5.get("screenJitterPct"), b5.get("distMin"), b5.get("distMax"), b5.get("offScreen"), b5.get("minDiameterPct")))
    print("      top", b5.get("top"))
    print("   B6", [(l.get("flat"), l.get("fx"), l.get("sound"), l.get("camJerkDeg")) for l in b6])
    print("   B7", [(p.get("footFlat"), p.get("launchStepMaxPct"), p.get("landFlat")) for p in b7])
    print("   B8 runup %s undriven %s counts %s result+%s fovEnd %s" % (b8.get("runupS"), b8.get("undrivenFrames"), b8.get("counts"), b8.get("resultAfterStopS"), b8.get("fovEnd")))
