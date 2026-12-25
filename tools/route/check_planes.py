"""速い信号が、すぐ隣の面(層3なら層4の電源の面)の切れ目をまたいでいる所を数える。引数: 基板"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from boardlib import *; import pcbnew as p, collections
b = p.LoadBoard(sys.argv[1]); sh = lambda n: n.split('/')[-1]; mx = lambda v: p.ToMM(v) - 50
Z = [(sh(z.GetNetname()), z.GetFilledPolysList(p.In3_Cu)) for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(p.In3_Cu)]
def under(x, y):
    for n, P in Z:
        if P.Contains(p.VECTOR2I(p.FromMM(x + 50), p.FromMM(y + 50))): return n
L = collections.defaultdict(lambda: [0, 0, 0]); where = collections.defaultdict(list)
for t in b.GetTracks():
    n = sh(t.GetNetname())
    if t.GetClass() == 'PCB_VIA' or not (fast(n) or n in ('HSE_IN', 'HSE_XO')): continue
    a, e = t.GetStart(), t.GetEnd(); d = p.ToMM(t.GetLength()); L[n][0] += d
    if t.GetLayer() != p.In2_Cu: continue
    L[n][1] += d; k = max(1, int(d / .1)); pv = None
    for i in range(k + 1):
        x, y = mx(a.x + (e.x - a.x) * i / k), mx(a.y + (e.y - a.y) * i / k); u = under(x, y)
        if u and pv and u != pv: L[n][2] += 1; where[n].append((round(x, 1), round(y, 1), pv + '→' + u))
        pv = u or pv
print('速い信号', len(L), '本  全長 %.0f mm  うち層3 %.0f mm' % (sum(v[0] for v in L.values()), sum(v[1] for v in L.values())))
bad = {n: v for n, v in L.items() if v[2]}; print('面の切れ目をまたぐ線', len(bad)); [print('  ', n, '層3 %.1f mm' % v[1], 'またぎ', v[2], where[n]) for n, v in sorted(bad.items())]
