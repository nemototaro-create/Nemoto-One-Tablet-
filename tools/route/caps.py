"""配線のすき間に、メモリ周りのコンデンサを置き直す。使い方: python3 caps.py 基板   → tools/ddr_parts.json"""
import sys, os, json, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ddrlib import *
D = json.load(open(HERE + '/tools/route/ddr.json')); b = p.LoadBoard(sys.argv[1]); F = {f.GetReference(): f for f in b.GetFootprints()}; [f.BuildCourtyardCaches() for f in F.values()]
X0, Y0, X1, Y1 = 44., 20., 84., 47.; g = .05; W, H = int((X1 - X0) / g) + 1, int((Y1 - Y0) / g) + 1; yy, xx = np.mgrid[0:H, 0:W]; xx = X0 + xx * g; yy = Y0 + yy * g
def seg(M, x1, y1, x2, y2, r):
    a, c = max(0, int((min(x1, x2) - r - X0) / g)), max(0, int((min(y1, y2) - r - Y0) / g)); e, f = int((max(x1, x2) + r - X0) / g) + 2, int((max(y1, y2) + r - Y0) / g) + 2; X, Y = xx[c:f, a:e], yy[c:f, a:e]
    if not X.size: return
    L = (x2 - x1) ** 2 + (y2 - y1) ** 2; t = np.clip(((X - x1) * (x2 - x1) + (Y - y1) * (y2 - y1)) / L, 0, 1) if L else 0; M[c:f, a:e] |= (X - x1 - t * (x2 - x1)) ** 2 + (Y - y1 - t * (y2 - y1)) ** 2 < (r - 1e-6) ** 2
def rect(M, x, y, w, h):
    a, c, e, f = [int(round(v)) for v in ((x - w / 2 - X0) / g, (y - h / 2 - Y0) / g, (x + w / 2 - X0) / g + 1, (y + h / 2 - Y0) / g + 1)]; M[max(0, c):max(0, f), max(0, a):max(0, e)] = True
CL = .10; cu = np.zeros((H, W), bool); via = np.zeros((H, W), bool); crt = np.zeros((H, W), bool)   # 裏の銅 / ビアを置けない所 / 他の部品の場所
RT = .2 + .10; tk = np.zeros((H, W), bool)   # tk: 基準電圧の細い線の中心を通せない所
for n, l, w, pts in D['tracks']:
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if l == 2: seg(cu, x1, y1, x2, y2, w / 2 + CL)
        if l == 2 and n != 'VREF_DDR': seg(tk, x1, y1, x2, y2, w / 2 + CL + .07)
        seg(via, x1, y1, x2, y2, w / 2 + RT)
for n, x, y in D['vias']:
    if n != 'VREF_DDR': seg(tk, x, y, x, y, .2 + CL + .07)
    seg(cu, x, y, x, y, .2 + CL); seg(via, x, y, x, y, .2 + RT)
FIX = {}
def addpart(f, x=None):
    for q in f.Pads():
        c = q.GetBoundingBox(); x, y, w, h = mmx(q.GetPosition().x), mmx(q.GetPosition().y), p.ToMM(c.GetWidth()), p.ToMM(c.GetHeight())
        if X0 < x < X1 and Y0 < y < Y1:
            if q.IsOnLayer(p.B_Cu): rect(cu, x, y, w + 2 * CL, h + 2 * CL); rect(tk, x, y, w + 2 * CL + .14, h + 2 * CL + .14)
            rect(via, x, y, w + 2 * RT, h + 2 * RT)
    if f.IsFlipped(): c = f.GetCourtyard(p.B_CrtYd).BBox(); rect(crt, mmx(c.GetCenter().x), mmx(c.GetCenter().y), p.ToMM(c.GetWidth()), p.ToMM(c.GetHeight()))
for r, f in F.items():
    if r not in ('LCD1', 'BT1') and (r not in MOVE or r in FIX): addpart(f)
I = lambda M: np.pad(np.cumsum(np.cumsum(M.astype(np.int32), 0), 1), ((1, 0), (1, 0)))
def cnt(S, cx, cy, w, h):   # 中心が (cx,cy) セルずれた長方形の中の数を、全部の位置で
    a, c = int(round(w / 2 / g)), int(round(h / 2 / g)); R = np.full((H, W), 9999, np.int32); m = max(a, c) + max(abs(cx), abs(cy)) + 1
    y0, y1, x0, x1 = m, H - m, m, W - m; sl = lambda dy, dx: S[y0 + dy:y1 + dy, x0 + dx:x1 + dx]; R[y0:y1, x0:x1] = sl(cy + c + 1, cx + a + 1) - sl(cy - c, cx + a + 1) - sl(cy + c + 1, cx - a) + sl(cy - c, cx - a); return R
PW, PH, DX = .56, .62, .48; o = int(round(DX / g))
ball = {(f, q.GetNumber()): (mmx(q.GetPosition().x), mmx(q.GetPosition().y), short(q.GetNetname())) for f in ('U301', 'U1') for q in F[f].Pads()}
ends = {}
for n, l, w, pts in D['tracks']: ends.setdefault((round(pts[0][0], 2), round(pts[0][1], 2)), pts[-1])
tip = lambda r, t: tuple(ends.get((round(ball[r, t][0], 2), round(ball[r, t][1], 2)), ball[r, t][:2]))
vb = lambda r: [t for (f, t), v in ball.items() if f == r and v[2] == 'VDD_DDR']
Q = [('C316', [tip('U301', 'M8')]), ('C317', [tip('U301', 'H1')]), ('C205', [tip('U1', 'AB19')])]
mem = [tip('U301', t) for t in sorted(vb('U301'))]; cpu = [tip('U1', t) for t in vb('U1')]
use = {q: 0 for q in mem + cpu}; order = [f'C{i}' for i in (301, 302, 303, 304, 305, 306, 307, 308, 309, 318, 319, 320, 321, 322, 323)] + [f'C{i}' for i in (231, 232, *range(224, 231))] + [f'C{i}' for i in range(310, 314)]
out = dict(FIX); far = []
gnd = [(x, y) for n, x, y in D['vias'] if n == 'GND']
AV = json.load(open(sys.argv[2])) if len(sys.argv) > 2 and os.path.exists(sys.argv[2]) else {}
def reach(t):
    """基準電圧のビア t から、裏の層だけを通って行ける場所"""
    import collections; M = np.zeros((H, W), bool); i, j = int(round((t[1] - Y0) / g)), int(round((t[0] - X0) / g)); Q = collections.deque([(i, j)]); M[i, j] = True
    while Q:
        i, j = Q.popleft()
        for a, c in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < H and 0 <= c < W and not M[a, c] and not tk[a, c] and abs(a - i) < 200: M[a, c] = True; Q.append((a, c))
    return M
def place(r, targets, share=False):
    global cu, via, crt
    Sc, Sv, Sk = I(cu), I(via), I(crt); best = None; RE = reach(targets[0]) if r in ('C316', 'C317', 'C205') else None
    for rot in (0, 90, 180, 270):
        s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[rot]; dx, dy = s[0] * o, s[1] * o; w, h = (PW, PH) if s[1] == 0 else (PH, PW); cw, ch = (1.92, .98) if s[1] == 0 else (.98, 1.92)
        ok = (cnt(Sc, dx, dy, w, h) == 0) & (cnt(Sc, -dx, -dy, w, h) == 0) & (cnt(Sk, 0, 0, cw, ch) == 0); 
        for sg in (1, -1): ok &= cnt(Sv, sg * dx, sg * dy, 1.6, 1.6) < 33 * 33 - 25   # それぞれの端子の近くに、ビアを置ける場所があること
        if RE is not None and (ok & np.roll(RE, (-dy, -dx), (0, 1))).any(): ok &= np.roll(RE, (-dy, -dx), (0, 1))   # 端子1が、つなぐ相手から裏の層で届く所
        for ax, ay in AV.get(r, []): ok &= np.hypot(xx - ax, yy - ay) > .7   # 前に試して、つなげなかった場所
        if not ok.any(): continue
        for t in targets:
            c = np.hypot(xx + s[0] * DX - t[0], yy + s[1] * DX - t[1]) + (0 if share else 1.6 * use.get(t, 0)); c = np.where(ok, c, 1e9); k = int(np.argmin(c)); v = c.flat[k]
            if best is None or v < best[0]: best = (v, float(xx.flat[k]), float(yy.flat[k]), rot, t, s)
    if best is None or best[0] > 30: raise SystemExit('置けない ' + r)
    v, x, y, rot, t, s = best
    if t in use: use[t] += 1
    d = math.hypot(x + s[0] * DX - t[0], y + s[1] * DX - t[1]); far.append((round(d, 1), r)); w, h = (PW, PH) if s[1] == 0 else (PH, PW)
    for sg in (1, -1): rect(cu, x + sg * s[0] * DX, y + sg * s[1] * DX, w + 2 * CL, h + 2 * CL); rect(via, x + sg * s[0] * DX, y + sg * s[1] * DX, w + 2 * RT, h + 2 * RT)
    for sg in (1, -1): rect(tk, x + sg * s[0] * DX, y + sg * s[1] * DX, w + 2 * CL + .14, h + 2 * CL + .14)
    rect(crt, x, y, *((1.86, .94) if s[1] == 0 else (.94, 1.86)))
    # 裏に置いた部品の端子1は、角度 a のとき (-cos a, sin a) の向き … 実物で確かめて合わせる
    out[r] = [round(x, 3), round(y, 3), None, 'B', [round(x + s[0] * DX, 3), round(y + s[1] * DX, 3)]]
for r, t in Q: place(r, t)
for r in order: place(r, cpu if r[1] == '2' else mem)
out.update(json.load(open(HERE + '/tools/route/frozen.json')))   # 配線したときに周りにあった部品は動かさない
json.dump(out, open(HERE + '/tools/ddr_parts.json', 'w'), indent=0); print('電源端子からの距離(mm) 遠い順', sorted(far)[::-1])
