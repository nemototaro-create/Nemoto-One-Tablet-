"""全体の配線の結果を board.json に直す。使い方: python3 apply_board.py 問題.txt 結果.out"""
import sys, os, json, math
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from boardlib import *
HERE = os.path.dirname(os.path.abspath(__file__)); prob, res = sys.argv[1:3]
ZN = []; obs = []; hole = []; names = ['']; cls = [0]
for l in open(prob):
    t = l.split()
    if t[0] == 'ZONE': ZN.append(tuple(map(float, t[1:5])))
    elif t[0] == 'NET': names.append(t[1]); cls.append(int(t[2]))
    elif t[0] == 'OBS': v = list(map(float, t[5:])); obs.append((int(t[1]), int(t[2]), int(t[3]), list(zip(v[::2], v[1::2]))))
    elif t[0] == 'HOLE': hole.append(tuple(map(float, t[1:4])))
idn = {n: i for i, n in enumerate(names)}; inz = lambda x, y: any(a - 1e-6 <= x <= c + 1e-6 and b - 1e-6 <= y <= d + 1e-6 for a, b, c, d in ZN)
WID = {0: (.12, .10, .12), 1: (.30, .10, .20)}; inf = lambda x, y: any(a - 1e-6 <= x <= c + 1e-6 and b - 1e-6 <= y <= d + 1e-6 for a, b, c, d in FINE)
def simp(q):
    o = [q[0]]
    for i in range(1, len(q) - 1):
        (a, b), (c, d), (e, f) = o[-1], q[i], q[i + 1]
        if abs((c - a) * (f - d) - (d - b) * (e - c)) > 1e-7 or (c - a) * (e - c) + (d - b) * (f - d) < 0: o.append(q[i])
    return o + ([q[-1]] if len(q) > 1 else [])
T, V, bad, run, cur = [], {}, [], [], None
def flush():
    global run
    if len(run) < 2: run = []; return
    n = cur; k = cls[idn[n]]; z0 = None
    def emit(l, pts, z): pts = simp(pts); T.extend([n, l, WID[k][z], [a, b]] for a, b in zip(pts, pts[1:]))
    pts = [run[0][1:]]; L = run[0][0]
    for a, b in zip(run, run[1:]):
        if a[0] != b[0]:
            if len(pts) > 1: emit(L, pts, z0)
            V[(n, b[1], b[2])] = 1; pts = [b[1:]]; L = b[0]; z0 = None; continue
        z = 1 if inz(*a[1:]) or inz(*b[1:]) else 2 if inf(*a[1:]) or inf(*b[1:]) else 0
        if z0 is not None and z != z0: emit(L, pts, z0); pts = [a[1:]]
        pts.append(b[1:]); z0 = z
    if len(pts) > 1: emit(L, pts, z0)
    run = []
for l in open(res):
    t = l.split()
    if t[0] == 'U':
        flush(); cur = t[2]
        if t[4] != '0': bad.append(cur)
    elif t[0] == 'J': flush()
    else: run.append((int(t[0]), float(t[1]), float(t[2])))
flush(); print('まだぶつかる線', len(bad), bad[:20])
u = {}   # 同じ線の重複を消す
for n, l, w, (a, b) in T: k = (n, l, min(a, b), max(a, b)); u[k] = max(w, u.get(k, 0))
T = [[n, l, w, [list(a), list(b)]] for (n, l, a, b), w in u.items()]
# ───── 電源と GND の細い線を、すき間のある所だけ太くする ─────
G = 1.0; H = defaultdict(list)
def add(mask, nid, geo):
    xs = [q[0] for q in geo[1]]; ys = [q[1] for q in geo[1]]; r = geo[2]
    for i in range(int((min(xs) - r - .6) // G), int((max(xs) + r + .6) // G) + 1):
        for j in range(int((min(ys) - r - .6) // G), int((max(ys) + r + .6) // G) + 1): H[(i, j)].append((mask, nid, geo))
for m, nid, kd, q in obs: add(m, nid, ['p', q, .08 if kd == 2 else 0])
GE = []
for n, l, w, (a, b) in T: GE.append(['s', [a, b], w / 2]); add(1 << l, idn[n], GE[-1])
for n, x, y in V: add(7, idn[n], ('s', [(x, y), (x, y)], .2))
def ps(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = dx * dx + dy * dy; t = 0 if L == 0 else max(0, min(1, ((px - a[0]) * dx + (py - a[1]) * dy) / L)); return math.hypot(a[0] + t * dx - px, a[1] + t * dy - py)
def cross(a, b, c, d):
    o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0
def ss(a, b, c, d): return 0 if cross(a, b, c, d) else min(ps(*a, c, d), ps(*b, c, d), ps(*c, a, b), ps(*d, a, b))
def inside(q, x, y): return sum((q[i][1] > y) != (q[i-1][1] > y) and x < (q[i-1][0] - q[i][0]) * (y - q[i][1]) / (q[i-1][1] - q[i][1]) + q[i][0] for i in range(len(q))) % 2 == 1
def gap(a, b, mask, nid):
    """線分 ab から、ほかの網の銅までの距離"""
    best = 9; seen = set()
    for i in range(int(min(a[0], b[0]) // G), int(max(a[0], b[0]) // G) + 1):
        for j in range(int(min(a[1], b[1]) // G), int(max(a[1], b[1]) // G) + 1):
            for o in H[(i, j)]:
                if id(o) in seen or not (o[0] & mask) or o[1] == nid: continue
                seen.add(id(o)); k, q, r = o[2]
                if k == 's': d = ss(a, b, *q) - r
                else: d = 0 if inside(q, *a) or inside(q, *b) else min(ss(a, b, q[i2 - 1], q[i2]) for i2 in range(len(q))) - r
                if d < best: best = d
    return best
wide = 0
for ti, t in enumerate(T):
    n, l, w, (a, b) = t
    if cls[idn[n]] != 1: continue
    g = gap(a, b, 1 << l, idn[n]); c = .10 if inz(*a) and inz(*b) else .13
    for W in ((.6, .5, .4, .3, .25, .2, .15, .12) if n not in ('GND',) else (.4, .3, .25, .2, .15, .12)):
        if W > w and g - W / 2 >= c: t[2] = W; GE[ti][2] = W / 2; wide += 1; break
vias = [[n, round(x, 4), round(y, 4)] for n, x, y in V]
# ───── 表と裏の GND を内側の面につなぐビアを、空いている所に足す ─────
vh = [(x, y, .5) for n, x, y in vias] + [(x, y, d / 2 + .38) for x, y, d in hole]; st = 0; gi = idn['GND']
for i in range(1, 25):
    for j in range(1, 20):
        done = False
        for dx, dy in ((0, 0), (.6, 0), (-.6, 0), (0, .6), (0, -.6), (.6, .6), (-.6, -.6), (1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2)):
            x, y = i * 4 + dx, j * 4 + dy
            if done or not (1 < x < 99 and 1 < y < 79) or any(abs(x - a) < 3 and abs(y - c) < 3 and math.hypot(x - a, y - c) < (1.2 if k < len(vias) and vias[k][0] == 'GND' else e) for k, (a, c, e) in enumerate(vh)): continue
            if gap((x, y), (x, y), 7, gi) < .2 + .2 or any(kd == 0 and (m & 5) and nid == gi and (inside(q, x, y) or min(ps(x, y, q[e - 1], q[e]) for e in range(len(q))) < .3) for m, nid, kd, q in obs if abs(q[0][0] - x) < 4 and abs(q[0][1] - y) < 4): continue
            if any(inside(q, x, y) for D in (PLANE2,) for nn, q in D.items()) and st < 0: continue
            vias.append(['GND', round(x, 4), round(y, 4)]); vh.insert(len(vias) - 1, (x, y, .5)); add(7, gi, ('s', [(x, y), (x, y)], .2)); st += 1; done = True
json.dump(dict(tracks=[[n, l, w, [[round(a[0], 4), round(a[1], 4)], [round(b[0], 4), round(b[1], 4)]]] for n, l, w, (a, b) in T], vias=vias), open(HERE + '/board.json', 'w'), separators=(',', ':'))
print('線分', len(T), '太くした線', wide, 'ビア', len(vias), 'うち面どうしをつなぐ GND', st)
