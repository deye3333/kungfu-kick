import json, glob, os, hashlib, html
WANT = '49d3028b6d6b2100556f2cda019a573c05aab3a37288c69e59058b21643262f5'
OUT = r'F:\KungfuKick\blender\brick\brickkit.py'
B, E = '#@@KKB' + '_BEGIN@@', '#@@KKB' + '_END@@'
def strings(o):
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for v in o.values(): yield from strings(v)
    elif isinstance(o, list):
        for v in o: yield from strings(v)
import re, textwrap
f = r'C:\Users\conta\.claude\projects\F--Frogloria\25803040-02d0-457f-88e2-4a638eb7a91f.jsonl'
done = False
seen = set()
for line in open(f, encoding='utf-8', errors='replace'):
    if B not in line: continue
    try: obj = json.loads(line)
    except Exception: continue
    for s in strings(obj):
        i, j = s.rfind(B), s.rfind(E)
        if i < 0 or j < i: continue
        raw = s[i + len(B):j].replace('\r\n', '\n')
        cands = []
        for body in (raw, textwrap.dedent(raw), re.sub(r'(?m)^      ', '', raw), re.sub(r'(?m)^    ', '', raw)):
            body = body.strip('\n') + '\n'
            cands += [body, html.unescape(body)]
        for cand in cands:
            h = hashlib.sha256(cand.encode('utf-8')).hexdigest()
            if h == WANT and not done:
                os.makedirs(os.path.dirname(OUT), exist_ok=True)
                open(OUT, 'wb').write(cand.encode('utf-8')); done = True; print('OK', len(cand), cand.count('\n'))
        if not done:
            k = (len(raw))
            if k not in seen:
                seen.add(k); c = cands[3]; print('MISMATCH', len(c.encode()), c.count('\n'), hashlib.sha256(c.encode()).hexdigest()[:12], repr(c[:60]))
    if done: break
print('DONE' if done else 'NOT FOUND')
