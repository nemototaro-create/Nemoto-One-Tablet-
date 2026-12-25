"""メモリ関係の網が、基板の上で本当に全部つながっているかを、図形の重なりから確かめる(配線プログラムとも DRC とも別の計算)。引数: 基板"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ddrlib import *
b = p.LoadBoard(sys.argv[1]); b.BuildConnectivity(); print('基板全体の未配線(KiCad の接続計算)', b.GetConnectivity().GetUnconnectedCount(True))
CU = [l for l in b.GetEnabledLayers().CuStack()]; nets = {}
for f in b.GetFootprints():
    for q in f.Pads(): nets.setdefault(short(q.GetNetname()), []).append(q)
tr = {}; [tr.setdefault(short(t.GetNetname()), []).append(t) for t in b.GetTracks()]
zn = {}; [zn.setdefault(short(z.GetNetname()), []).append(z) for z in b.Zones() if not z.GetIsRuleArea()]
def groups(n):
    it = []   # (物, 層, 形)
    for x in nets.get(n, []) + tr.get(n, []):
        for l in CU:
            if x.IsOnLayer(l): it.append((x.m_Uuid.AsString(), l, x.GetEffectiveShape(l), x))
    par = {i[0]: i[0] for i in it}
    def fd(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for z in zn.get(n, []):
        for l in CU:
            if not z.IsOnLayer(l): continue
            P = z.GetFilledPolysList(l)
            for k in range(P.OutlineCount()):
                key = f'zone{id(z)}.{l}.{k}'; par[key] = key; S = p.SHAPE_POLY_SET(P.Outline(k)); [S.AddHole(P.Hole(k, h)) for h in range(P.HoleCount(k))]
                for u, l2, s, x in it:
                    if l2 == l and S.Collide(x.GetPosition() if x.GetClass() != 'PCB_TRACK' else x.GetStart(), 1000): par[fd(u)] = fd(key)
    for l in CU:
        L = [i for i in it if i[1] == l]; L = [(i, i[3].GetBoundingBox()) for i in L]
        for a in range(len(L)):
            for c in range(a):
                if L[a][1].Intersects(L[c][1]) and fd(L[a][0][0]) != fd(L[c][0][0]) and L[a][0][2].Collide(L[c][0][2], 0): par[fd(L[a][0][0])] = fd(L[c][0][0])
    return fd
ok = 0; bad = []
for n, L in sorted(nets.items()):
    if not (n.startswith(('DDR_', 'MEM_')) or n in ('VDD_DDR', 'VREF_DDR')): continue
    fd = groups(n); G_ = {}
    for q in L: G_.setdefault(fd(q.m_Uuid.AsString()), []).append(f'{q.GetParentFootprint().GetReference()}.{q.GetNumber()}')
    if len(G_) == 1: ok += 1
    else: bad.append((n, sorted(G_.values(), key=len)[:-1]))
print('全部つながっている網', ok); [print('つながっていない', *x) for x in bad]
fd = groups('GND'); main = {}
for q in nets['GND']: main.setdefault(fd(q.m_Uuid.AsString()), []).append(q)
M = max(main.values(), key=len); R = lambda q: q.GetParentFootprint().GetReference(); D = [q for q in nets['GND'] if R(q) in ('U301', 'C314', 'C315', 'R303') or R(q) in MOVE]; I = {q.m_Uuid.AsString() for q in M}
print('メモリ周りの GND 端子', len(D), ' 面につながっていない', [f'{R(q)}.{q.GetNumber()}' for q in D if q.m_Uuid.AsString() not in I] or 'なし')
