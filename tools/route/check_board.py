"""基板全体の確認(配線プログラムとは別の計算)。使い方: python3 check_board.py 基板 [電圧計算の作業フォルダ]
1) すべての網が図形の重なりだけでつながっているか  2) 速い信号の長さ  3) 電源の電圧の下がり方に使う入力を書き出す"""
import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew as p; from collections import defaultdict
b = p.LoadBoard(sys.argv[1]); b.BuildConnectivity(); sh = lambda n: n.split('/')[-1]; mx = lambda v: p.ToMM(v) - 50; CU = list(b.GetEnabledLayers().CuStack())
pads, tr, zn = defaultdict(list), defaultdict(list), defaultdict(list)
for f in b.GetFootprints():
    for q in f.Pads():
        if q.GetNetname() and mx(q.GetPosition().x) < 101: pads[q.GetNetname()].append(q)
for t in b.GetTracks(): tr[t.GetNetname()].append(t)
for z in b.Zones():
    if not z.GetIsRuleArea(): zn[z.GetNetname()].append(z)
class U(dict):
    def f(s, a):
        while s.setdefault(a, a) != a: s[a] = s[s[a]]; a = s[a]
        return a
    def j(s, a, c): s[s.f(a)] = s.f(c)
G = 1.0; bad = []; ok = 0
def cells(bb): return ((i, j) for i in range(int(mx(bb.GetLeft()) // G), int(mx(bb.GetRight()) // G) + 1) for j in range(int(mx(bb.GetTop()) // G), int(mx(bb.GetBottom()) // G) + 1))
for n, L in pads.items():
    if len(L) < 2 or sh(n).startswith('unconnected'): continue
    u = U(); H = defaultdict(list); it = L + tr[n]
    for i, x in enumerate(it):
        for l in CU:
            if x.IsOnLayer(l): s = x.GetEffectiveShape(l); [H[(l, c)].append((i, s)) for c in cells(x.GetBoundingBox())]
    for v in H.values():
        for a in range(len(v)):
            for c in range(a):
                if u.f(v[a][0]) != u.f(v[c][0]) and v[a][1].Collide(v[c][1], 0): u.j(v[a][0], v[c][0])
    for zi, z in enumerate(zn[n]):
        for l in CU:
            if not z.IsOnLayer(l): continue
            P = z.GetFilledPolysList(l)
            for k in range(P.OutlineCount()):
                S = p.SHAPE_POLY_SET(P.Outline(k)); [S.AddHole(P.Hole(k, h)) for h in range(P.HoleCount(k))]; bb = P.Outline(k).BBox(); key = f'z{zi}.{l}.{k}'
                for i, x in enumerate(it):
                    if x.IsOnLayer(l) and bb.Intersects(x.GetBoundingBox()) and u.f(i) != u.f(key):
                        pts = [x.GetPosition()] if x.GetClass() != 'PCB_TRACK' else [x.GetStart(), x.GetEnd()]
                        if any(S.Collide(q, p.FromMM(.05)) for q in pts) or S.Collide(x.GetEffectiveShape(l), 0): u.j(i, key)
                for zj in range(zi):   # 重なり合う面どうし(同じ層)
                    pass
    g = defaultdict(list); [g[u.f(i)].append(f'{q.GetParentFootprint().GetReference()}.{q.GetNumber()}') for i, q in enumerate(L)]
    if len(g) == 1: ok += 1
    else: bad.append((sh(n), sorted(g.values(), key=len)[:-1]))
print('KiCad が数える未配線', b.GetConnectivity().GetUnconnectedCount(True), ' 全部つながっている網', ok, ' つながっていない網', len(bad)); [print('  ', n, g[:6]) for n, g in bad[:30]]
ln = defaultdict(float); nv = defaultdict(int)
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA': nv[sh(t.GetNetname())] += 1
    else: ln[sh(t.GetNetname())] += p.ToMM(t.GetLength())
def grp(name, L):
    L = [n for n in L if n in ln]; v = {n: round(ln[n], 1) for n in L}; print(f'{name}: 長さ {min(v.values())}〜{max(v.values())} mm  差 {max(v.values()) - min(v.values()):.1f} mm  ビア 最大 {max(nv[n] for n in L)}')
grp('USB 充電口', ['OTG_DP', 'OTG_DM']); grp('USB 機器用', ['USBH_DP', 'USBH_DM']); grp('USB 操作用', ['CON_DP', 'CON_DM'])
tot = {f'{c}{i}': ln[f'LCD_{c}{i}'] + ln[f'TFT_{c}{i}'] for c in 'RGB' for i in range(8)} | {k: ln['LCD_' + k] + ln['TFT_' + k] for k in ('CLK', 'DE', 'HS', 'VS')}; print('画面の信号(抵抗の前後の合計)', round(min(tot.values()), 1), '〜', round(max(tot.values()), 1), 'mm  時計', round(tot['CLK'], 1))
grp('microSD', ['SD_D0', 'SD_D1', 'SD_D2', 'SD_D3', 'SD_CMD', 'SDC_CK']); grp('Wi-Fi SDIO', ['WL_D0', 'WL_D1', 'WL_D2', 'WL_D3', 'WL_CMD', 'WL_SCK']); grp('24MHz', ['HSE_IN', 'HSE_XO']); grp('32kHz', ['LSE_IN', 'LSE_OUT'])
print('ビア', sum(t.GetClass() == 'PCB_VIA' for t in b.GetTracks()), ' 線の合計', round(sum(ln.values()) / 1000, 2), 'm')
if len(sys.argv) > 2:
    D = sys.argv[2]; os.makedirs(D, exist_ok=True); full = {sh(n): n for n in pads}
    LOAD = {'VDDCORE': (1.2, ['L101.2'], {'U1.*': 1}), 'VDD_DDR': (.7, ['L102.2'], {'U301.*': .6, 'U1.*': .4}), 'VDD': (.5, ['L103.2'], {'U1.*': .6, 'U501.20': .4}), '3V3': (1.0, ['L104.2'], {'J803.1': .25, 'J803.17': .25, 'J901.7': .25, 'U801.6': .05, 'J902.7': .05, 'U101.19': .075, 'U101.22': .075}),
        'VSYS': (2.5, ['L1001.2'], {'U101.8': .1, 'U101.12': .1, 'U101.24': .1, 'U101.28': .1, 'L105.1': .3, 'U501.5': .1, 'U1101.1': .06, 'L901.1': .1, 'U601.7': .02, 'U601.8': .02}), '+5V': (1.0, ['U101.34', 'U101.37'], {'U701.2': .25, 'U701.3': .25, 'U701.4': .25, 'U701.5': .25}),
        'VBUS_IN': (2.0, ['J101.A4', 'J101.A9'], {'F101.1': 1}), 'VBUS_CHG': (2.0, ['F101.2'], {'U1001.1': .5, 'U1001.24': .5}), 'VBAT': (2.5, ['R1010.2'], {'U1001.13': .5, 'U1001.14': .5}), 'BAT_P': (2.5, ['F1001.2'], {'R1010.1': 1}), 'BAT_CONN': (2.5, ['J1001.1'], {'F1001.1': 1}),
        'USBH_VBUS': (.9, ['U701.14', 'U701.15'], {'J701.A4': .5, 'J701.A9': .5}), 'LCD_VIN': (.5, ['U1101.6'], {'L1101.1': .9, 'U1102.16': .1}), 'BL_A': (.18, ['D901.1'], {'J901.1': .5, 'J901.2': .5}), 'BL_K': (.18, ['J901.3', 'J901.4'], {'R901.1': 1}), 'CHG_SW': (2.0, ['U1001.19', 'U1001.20'], {'L1001.1': 1}), 'LX1': (1.2, ['U101.7'], {'L101.1': 1}), 'LX4': (1.2, ['U101.25'], {'L104.1': 1}), 'LX_BST': (1.5, ['L105.2'], {'U101.33': 1}), 'VDDA': (.02, ['U101.23'], {'U1.*': 1}), 'VDD_SD': (.2, ['U101.20'], {'J801.4': 1})}
    LI = {l: i for i, l in enumerate(CU)}
    for n, (I, src, snk) in LOAD.items():
        N = full[n]; P = {}
        for q in pads[N]: P.setdefault(q.GetParentFootprint().GetReference(), []).append(q)
        find = lambda k: [q for q in P.get(k.split('.')[0], []) if k.endswith('.*') or q.GetNumber() == k.split('.')[1]]
        o = []; bx = [1e9, 1e9, -1e9, -1e9]
        def poly(l, c, w): o.append(f'P {l} {w} {c.PointCount()} ' + ' '.join(f'{mx(c.CPoint(i).x):.3f} {mx(c.CPoint(i).y):.3f}' for i in range(c.PointCount())))
        def grow(bb): bx[0] = min(bx[0], mx(bb.GetLeft())); bx[1] = min(bx[1], mx(bb.GetTop())); bx[2] = max(bx[2], mx(bb.GetRight())); bx[3] = max(bx[3], mx(bb.GetBottom()))
        for z in zn[N]:
            for l in CU:
                if z.IsOnLayer(l):
                    F = z.GetFilledPolysList(l)
                    for k in range(F.OutlineCount()): poly(LI[l], F.Outline(k), 1); [poly(LI[l], F.Hole(k, h), 0) for h in range(F.HoleCount(k))]; grow(F.Outline(k).BBox())
        order = o; o = [x for x in order]
        for x in pads[N] + [t for t in tr[N]]:
            grow(x.GetBoundingBox())
            for l in CU:
                if x.IsOnLayer(l) and not (x.GetClass() == 'PCB_VIA' and l not in (p.F_Cu, p.B_Cu)):
                    S = p.SHAPE_POLY_SET(); x.TransformShapeToPolygon(S, l, 0, p.FromMM(.01), p.ERROR_OUTSIDE); [poly(LI[l], S.Outline(k), 1) for k in range(S.OutlineCount())]
            if x.GetClass() == 'PCB_VIA': o.append(f'V {mx(x.GetPosition().x):.3f} {mx(x.GetPosition().y):.3f} {p.ToMM(x.GetDrillValue()) / 2}')
            elif x.GetClass() == 'PAD' and x.GetAttribute() == p.PAD_ATTRIB_PTH: o.append(f'V {mx(x.GetPosition().x):.3f} {mx(x.GetPosition().y):.3f} {p.ToMM(x.GetDrillSize().x) / 2}')
        def S(k, cur):
            Q = find(k)
            for q in Q: s = q.GetBoundingBox(); o.append(f'S {mx(q.GetPosition().x):.3f} {mx(q.GetPosition().y):.3f} {0 if q.IsOnLayer(p.F_Cu) else 5} {max(.1, min(p.ToMM(s.GetWidth()), p.ToMM(s.GetHeight())) / 2 - .02):.3f} {cur / len(Q):.6f} {q.GetParentFootprint().GetReference()}.{q.GetNumber()}')
        [S(k, I / len(src)) for k in src]; w = sum(snk.values()); [S(k, -I * v / w) for k, v in snk.items()]
        big = (bx[2] - bx[0]) * (bx[3] - bx[1]); open(f'{D}/{n}.txt', 'w').write(f'GRID {bx[0] - .5:.2f} {bx[1] - .5:.2f} {bx[2] + .5:.2f} {bx[3] + .5:.2f} {.1 if big > 900 and n not in ("VDD", "VDD_DDR") else .05}\n' + '\n'.join(o) + '\n')
