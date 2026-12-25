"""基板から、全体の配線問題を取り出す。使い方: python3 export_board.py 基板 出力.txt [pairs]   pairs=差動の組だけの問題"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from boardlib import *
import pcbnew as p
b = p.LoadBoard(sys.argv[1]); only = len(sys.argv) > 3 and sys.argv[3] == 'pairs'; sh = lambda n: n.split('/')[-1]; mx = lambda v: p.ToMM(v) - 50; b.BuildConnectivity()
CU = {p.F_Cu: 1, p.In2_Cu: 2, p.B_Cu: 4}; pads = {}; ALL = []
for f in b.GetFootprints():
    for q in f.Pads():
        n = sh(q.GetNetname()); ALL.append((f, q, n))
        if n and not n.startswith('unconnected'): pads.setdefault(n, []).append((f, q))
ids = {n: i + 1 for i, n in enumerate(sorted(n for n in pads if len(pads[n]) > 1))}; o = ['GRID 0 0 100 80 0.05'] + (['PAIRS'] if only else []) + ['ZONE 36.85 24.85 55.15 43.15', 'ZONE 68.7 26.9 76.3 40.1'] + ['FINE %g %g %g %g' % q for q in FINE]
for n in ids: o.append(f'NET {n} {1 if n in POWER else 0} {1 if n in FONLY else 4 if n in BONLY else 7} {1.7 if fast(n) else 1.05}')
def poly(s, q, nid, mask, kind):
    for k in range(s.OutlineCount()):
        c = s.Outline(k); L = [(mx(c.CPoint(i).x), mx(c.CPoint(i).y)) for i in range(c.PointCount())]; o.append(f'OBS {mask} {nid} {kind} {len(L)} ' + ' '.join(f'{x:.4f} {y:.4f}' for x, y in L))
def shape(q, l, nid, mask, kind): s = p.SHAPE_POLY_SET(); q.TransformShapeToPolygon(s, l, 0, p.FromMM(.004), p.ERROR_OUTSIDE); poly(s, q, nid, mask, kind)
circ = lambda x, y, r: ' '.join(f'{x + r * math.cos(a * math.pi / 8):.4f} {y + r * math.sin(a * math.pi / 8):.4f}' for a in range(16))
for f, q, n in ALL:
    nid = ids.get(n, -1); x, y = mx(q.GetPosition().x), mx(q.GetPosition().y)
    if x > 101 or not (-1 < y < 81): continue
    if q.GetAttribute() == p.PAD_ATTRIB_NPTH: d = p.ToMM(q.GetDrillSize().x); o.append(f'OBS 7 -1 2 16 {circ(x, y, max(d, p.ToMM(q.GetDrillSize().y)) / 2)}'); o.append(f'HOLE {x} {y} {d}'); continue
    if f.GetReference().startswith('FID'):
        for l, m in CU.items(): q.IsOnLayer(l) and o.append(f'OBS {m} -1 0 16 {circ(x, y, p.ToMM(q.GetSize().x) / 2 + .5)}')
        continue
    big = min(p.ToMM(q.GetSize().x), p.ToMM(q.GetSize().y)) >= 1.2 and n == 'GND' and f.GetReference() in ('U801', 'U601', 'U1004', 'U1001', 'U1102', 'U701', 'U101')
    if q.GetAttribute() == p.PAD_ATTRIB_PTH: shape(q, p.F_Cu, nid, 7, 1); o.append(f'HOLE {x:.4f} {y:.4f} {p.ToMM(q.GetDrillSize().x)}'); nid > 0 and o.append(f'SEED {nid} 7 {x:.4f} {y:.4f}'); continue
    for l, m in CU.items():
        if q.IsOnLayer(l): shape(q, l, nid, m, 5 if big else 0)
for d in b.GetDrawings():   # 金色のロゴと文字
    m = CU.get(d.GetLayer(), 0)
    if m and d.GetClass() == 'PCB_TEXT': q = d.GetBoundingBox(); x0, y0, x1, y1 = (mx(v) for v in (q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom())); print('文字の範囲 %.1f %.1f %.1f %.1f' % (x0, y0, x1, y1)); o.append(f'OBS {m} -1 0 4 {x0} {y0} {x1} {y0} {x1} {y1} {x0} {y1}')
    elif m: s = p.SHAPE_POLY_SET(); d.TransformShapeToPolygon(s, d.GetLayer(), p.FromMM(.05), p.FromMM(.01), p.ERROR_OUTSIDE); poly(s, None, -1, m, 0)
ddr = lambda n: n.startswith(('DDR_D', 'DDR_A', 'DDR_B', 'DDR_C', 'DDR_R', 'DDR_W', 'DDR_O', 'MEM_'))
for t in b.GetTracks():
    n = sh(t.GetNetname()); nid = ids.get(n, -1)
    if t.GetClass() == 'PCB_VIA': x, y = mx(t.GetPosition().x), mx(t.GetPosition().y); o.append(f'OBS 7 {nid} 1 16 {circ(x, y, p.ToMM(t.GetWidth(p.F_Cu)) / 2 * 1.02)}'); o.append(f'HOLE {x:.4f} {y:.4f} {p.ToMM(t.GetDrillValue())}'); o.append(f'SEED {nid} 7 {x:.4f} {y:.4f}'); continue
    m = CU.get(t.GetLayer(), 0); m and shape(t, t.GetLayer(), nid, m, 4 if ddr(n) or n.startswith(('USBH_D', 'OTG_D')) else 1)
    if n in ('VREF_DDR',) or n.startswith(('USBH_D', 'OTG_D')):
        for e in (t.GetStart(), t.GetEnd()): o.append(f'SEED {nid} {m} {mx(e.x):.4f} {mx(e.y):.4f}')
for f in b.GetFootprints():
    for z in f.Zones():
        if z.GetIsRuleArea(): s = p.SHAPE_POLY_SET(z.Outline()); m = sum(v for l, v in CU.items() if z.IsOnLayer(l)); poly(s, None, -1, m, 3)
box = lambda x0, y0, x1, y1, m=7: o.append(f'OBS {m} -1 3 4 {x0} {y0} {x1} {y0} {x1} {y1} {x0} {y1}')
for q in ((-1, -1, 101, .28), (-1, 79.72, 101, 81), (-1, -1, .28, 81), (99.72, -1, 101, 81)): box(*q)
for cx, cy, a in ((3, 3, 180), (97, 3, 270), (97, 77, 0), (3, 77, 90)):   # 角の丸み
    c = [(cx + 2.72 * math.cos(math.radians(a + i * 11.25)), cy + 2.72 * math.sin(math.radians(a + i * 11.25))) for i in range(9)] + [(cx + 4.2 * math.cos(math.radians(a + 45)), cy + 4.2 * math.sin(math.radians(a + 45)))]; o.append(f'OBS 7 -1 3 {len(c)} ' + ' '.join(f'{x:.4f} {y:.4f}' for x, y in c))
box(55.4, 23.9, 68.6, 44.5)   # メモリの線の間には、ほかの線を通さない
for L, D in ((2, PLANE3), (1, PLANE2)):
    for n, q in D.items(): o.append(f'PLANE {L} {ids[n]} .3 {len(q)} ' + ' '.join(f'{x} {y}' for x, y in q))
DV = 0; units = []; where = {}
def out(n, kind, prio, pins, extra=''): o.append(f'UNIT {ids[n]} {kind} {prio} {len(pins)} {extra} ' + ' '.join(f'{x:.4f} {y:.4f} {l}' for x, y, l in pins)); units.append((n, kind))
lay = lambda q: -1 if q.GetAttribute() == p.PAD_ATTRIB_PTH else 0 if q.IsOnLayer(p.F_Cu) else 2
pt = lambda q: (mx(q.GetPosition().x), mx(q.GetPosition().y), lay(q))
if only:
    for n, d in PAIRS.items(): (ax, ay, da), (bx, by, db) = d['a'], d['b']; out(n + '_DP', 3, 0, [(ax, ay, d['layer']), (bx, by, d['layer'])], f"{d['layer']} {da} {db}")
else:
    C = b.GetConnectivity(); PL = set(PLANE3) | set(PLANE2) | {'GND'}
    def cluster(q):   # もうつながっている線とビア
        seen, st, R = {q.m_Uuid.AsString()}, [q], []
        while st:
            a = st.pop(); R.append(a)
            for c in list(C.GetConnectedTracks(a)) + list(C.GetConnectedPads(a)):
                if c.GetClass() == 'ZONE' or c.m_Uuid.AsString() in seen: continue
                seen.add(c.m_Uuid.AsString()); st.append(c)
        return R
    inp = lambda poly, x, y: sum((poly[i][1] > y) != (poly[i-1][1] > y) and x < (poly[i-1][0] - poly[i][0]) * (y - poly[i][1]) / (poly[i-1][1] - poly[i][1]) + poly[i][0] for i in range(len(poly))) % 2 == 1
    for n, L in sorted(pads.items()):
        if len(L) < 2: continue
        if n in PL:
            for f, q in L:
                x, y, l = pt(q); k = f'{f.GetReference()}.{q.GetNumber()}'
                if x > 101 or k in {a for a, _ in KELVIN}: continue
                if l == -1 and (n == 'GND' or any(n in D and inp(D[n], x, y) for D in (PLANE2, PLANE3))): continue
                big = min(p.ToMM(q.GetSize().x), p.ToMM(q.GetSize().y)) >= 1.2
                cl = cluster(q); done = any(c.GetClass() == 'PCB_VIA' or (c.GetClass() == 'PAD' and c.GetAttribute() == p.PAD_ATTRIB_PTH) for c in cl)
                if done and not (k in HEAVY): continue
                d = 0 if f.GetReference() in ('U1',) else 1
                if not done: out(n, 1, d, [(x, y, l)]); where.setdefault(k, 0)
                where.setdefault(k, 0)
            for k, c in HEAVY.items():
                r, num = k.split('.'); hit = [q for f, q in L if f.GetReference() == r and q.GetNumber() == num]
                if hit:
                    q = max(hit, key=lambda a: a.GetSize().x * a.GetSize().y); s = [p.ToMM(q.GetBoundingBox().GetWidth()) / 2 - .1, p.ToMM(q.GetBoundingBox().GetHeight()) / 2 - .1]; x, y, l = pt(q)
                    for i in range(c): t = [(-.8, 0), (.8, 0), (0, -.8), (0, .8), (-.6, -.6), (.6, .6)][i % 6]; out(n, 2, 5, [(round((x + t[0] * s[0]) / .05) * .05, round((y + t[1] * s[1]) / .05) * .05, l)])
            for x, y in BRIDGE.get(n, ()): out(n, 2, 5, [(x, y, 1)])
            for a, c in KELVIN:
                H_ = {f'{f.GetReference()}.{q.GetNumber()}': q for f, q in L}
                if a in H_: out(n, 0, 2, [pt(H_[a]), pt(H_[c])])
        else:
            G = []; left = {q.m_Uuid.AsString(): q for f, q in L}
            while left: k, q = next(iter(left.items())); cl = cluster(q); G.append(cl); [left.pop(c.m_Uuid.AsString(), None) for c in cl]
            if len(G) == 1: continue
            G.sort(key=len); pins = []; tr = [g for g in G if any(c.GetClass() != 'PAD' for c in g)]; main = tr[-1] if tr else None
            for g in G:
                if g is main:
                    s = set()
                    for c in g:
                        if c.GetClass() == 'PCB_VIA': s.add((mx(c.GetPosition().x), mx(c.GetPosition().y), 9))
                        elif c.GetClass() == 'PCB_TRACK': s |= {(mx(e.x), mx(e.y), 9) for e in (c.GetStart(), c.GetEnd())}
                    pins += sorted(s)
                else: q = next(c for c in g if c.GetClass() == 'PAD'); pins.append(pt(q))
            pins = [a for a in pins if a[0] < 101]; ln = max(math.dist(a[:2], c[:2]) for a in pins for c in pins)
            pr = 2 if n in FONLY | BONLY else 3 if ln < 8 else 4; out(n, 0, pr, pins)
open(sys.argv[2], 'w').write('\n'.join(o) + '\n'); json.dump(dict(ids=ids), open(sys.argv[2] + '.json', 'w')); print('網', len(ids), '仕事', len(units), {k: sum(u[1] == k for u in units) for k in range(4)})
