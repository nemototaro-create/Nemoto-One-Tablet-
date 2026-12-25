"""できあがった基板ファイルから、メモリの線の長さと間隔を測り直して ST AN5122 の決まりと比べる(配線プログラムとは別の計算)。
使い方: python3 check_ddr.py 基板 [結果.json]"""
import sys, os, json, math, collections, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ddrlib import *
b = p.LoadBoard(sys.argv[1]); PS = {p.F_Cu: 6.14, p.B_Cu: 6.14, p.In2_Cu: 6.89}; DEP = {p.F_Cu: 0, p.In2_Cu: .70, p.B_Cu: 1.53}
T = collections.defaultdict(list); V = collections.defaultdict(list); P = collections.defaultdict(list)
for t in b.GetTracks():
    n = short(t.GetNetname())
    if t.GetClass() == 'PCB_VIA': V[n].append((mmx(t.GetPosition().x), mmx(t.GetPosition().y)))
    else: T[n].append((t.GetLayer(), mmx(t.GetStart().x), mmx(t.GetStart().y), mmx(t.GetEnd().x), mmx(t.GetEnd().y), p.ToMM(t.GetWidth())))
for f in b.GetFootprints():
    for q in f.Pads(): P[short(q.GetNetname())].append((f.GetReference(), q.GetNumber(), mmx(q.GetPosition().x), mmx(q.GetPosition().y), p.B_Cu if f.IsFlipped() else p.F_Cu))
def walk(n, a, c):
    """端子 a から c まで、銅の線を実際にたどって遅れ(ps)と長さ(mm)を出す(枝分かれは数えない)"""
    A = next(q for q in P[n] if q[0] == a); C = next(q for q in P[n] if q[0] == c); key = lambda l, x, y: (l, round(x, 3), round(y, 3)); G_ = collections.defaultdict(list)
    S = []
    for l, x1, y1, x2, y2, w in T[n]:   # 線の途中にあるビアのところで分ける
        q = [(math.hypot(x - x1, y - y1), x, y) for x, y in V[n] if abs((x - x1) * (y2 - y1) - (y - y1) * (x2 - x1)) < 1e-3 * math.hypot(x2 - x1, y2 - y1) and 0 < (x - x1) * (x2 - x1) + (y - y1) * (y2 - y1) < (x2 - x1) ** 2 + (y2 - y1) ** 2]; c = [(x1, y1)] + [(x, y) for d, x, y in sorted(q)] + [(x2, y2)]
        S += [(l, *u, *v, w) for u, v in zip(c, c[1:]) if u != v]
    for l, x1, y1, x2, y2, w in S: L = math.hypot(x2 - x1, y2 - y1); G_[key(l, x1, y1)].append((key(l, x2, y2), L * PS[l], L)); G_[key(l, x2, y2)].append((key(l, x1, y1), L * PS[l], L))
    for x, y in V[n]:
        for l in DEP:
            for m in DEP:
                if l != m: G_[key(l, x, y)].append((key(m, x, y), abs(DEP[l] - DEP[m]) * 7, abs(DEP[l] - DEP[m])))
    import heapq; s = min((k for k in G_ if k[0] == A[4]), key=lambda k: math.hypot(k[1] - A[2], k[2] - A[3])); e = min((k for k in G_ if k[0] == C[4]), key=lambda k: math.hypot(k[1] - C[2], k[2] - C[3]))
    assert math.hypot(s[1] - A[2], s[2] - A[3]) < .06 and math.hypot(e[1] - C[2], e[2] - C[3]) < .06, (n, A, s, C, e); D = {s: (0, 0)}; H = [(0, 0, s)]
    while H:
        d, L, k = heapq.heappop(H)
        if k == e: return d, L
        if d > D[k][0] + 1e-9: continue
        for m, dd, dl in G_[k]:
            if m not in D or d + dd < D[m][0] - 1e-9: D[m] = (d + dd, L + dl); heapq.heappush(H, (d + dd, L + dl, m))
    raise SystemExit('つながっていない ' + n)
R = {}; bad = []
rn = lambda n: next(q[0] for q in P[n] if q[0].startswith('RN'))
for i in range(16): R[f'DQ{i}'] = walk(f'DDR_DQ{i}', 'U1', 'U301')
for i in range(2): R[f'DQM{i}'] = walk(f'DDR_DQM{i}', 'U1', 'U301')
for q in ('DQS0', 'DQS1', 'CK'):
    for s in 'NP': R[f'{q}_{s}'] = walk(f'DDR_{q}_{s}', 'U1', 'U301')
for a in AC: u, v = walk('DDR_' + a, 'U1', rn('DDR_' + a)), walk('MEM_' + a, rn('MEM_' + a), 'U301'); R[a] = (u[0] + v[0] + 6.14, u[1] + v[1] + 1.0)
mm_ = lambda ps: ps / 6.14   # 決まりは mm で書かれているので、外側の層の長さに直して比べる
ck = (R['CK_N'][0] + R['CK_P'][0]) / 2; print(f"クロック {ck:.1f} ps = {mm_(ck):.2f} mm (実際の長さ N {R['CK_N'][1]:.2f} P {R['CK_P'][1]:.2f})  上限 120 mm")
def rule(n, v, lo, hi, what):
    ok = lo - 1e-6 <= v <= hi + 1e-6
    if not ok: bad.append((n, what, round(v, 2), f'許容 {lo}〜{hi}'))
for g in (0, 1):
    s = (R[f'DQS{g}_N'][0] + R[f'DQS{g}_P'][0]) / 2; d = {n: mm_(R[n][0] - s) for n in [f'DQ{i}' for i in range(8 * g, 8 * g + 8)] + [f'DQM{g}']}
    print(f'バイト{g}: DQS {mm_(s):.2f} mm、データ線との差 {min(d.values()):+.2f} 〜 {max(d.values()):+.2f} mm (許容 ±1.016)、クロックより {mm_(ck - s):.2f} mm 短い (許容 0〜14.99)')
    for n, v in d.items(): rule(n, v, -1.016, 1.016, 'DQSとの差')
    rule(f'DQS{g}', mm_(ck - s), 0, 14.986, 'クロックとの差')
d = {a: mm_(ck - R[a][0]) for a in AC}; print(f'アドレスと制御 24本: クロックより {min(d.values()):.2f} 〜 {max(d.values()):.2f} mm 短い (許容 0〜1.016)')
for n, v in d.items(): rule(n, v, 0, 1.016, 'クロックとの差')
for q in ('DQS0', 'DQS1', 'CK'): v = R[q + '_N'][1] - R[q + '_P'][1]; print(f'{q} の N と P の長さの差 {v:+.3f} mm')
# 間隔: BGA の外で、別の信号の線とのすき間を 0.1mm おきに測る
inz = lambda x, y: any(a <= x <= c and b_ <= y <= d_ for a, b_, c, d_ in ZONES); sig = [n for n in T if n.startswith(('DDR_', 'MEM_'))]; pt = collections.defaultdict(list)
pair = lambda n: n[:-2] if n.endswith(('_N', '_P')) else n
for n in sig:
    for l, x1, y1, x2, y2, w in T[n]:
        k = max(1, int(math.hypot(x2 - x1, y2 - y1) / .05))
        for i in range(k + 1): x, y = x1 + (x2 - x1) * i / k, y1 + (y2 - y1) * i / k; pt[l].append((x, y, w, pair(n), not inz(x, y)))
gap = []; name = sorted({pair(n) for n in sig}); num = {n: i for i, n in enumerate(name)}
for l, L in pt.items():
    A = np.array([(x, y, w, num[n], o) for x, y, w, n, o in L]); O = A[A[:, 4] > 0]
    for i in range(0, len(O), 400): q = O[i:i+400]; d = np.hypot(q[:, None, 0] - A[None, :, 0], q[:, None, 1] - A[None, :, 1]) - q[:, None, 2] / 2 - A[None, :, 2] / 2; d[q[:, None, 3] == A[None, :, 3]] = 9; gap.append(d.min(1))
gap = np.concatenate(gap); print(f'BGA の外での別の信号とのすき間: 最小 {gap.min():.3f} mm、0.30mm 以上(S-3S) {np.mean(gap > .295) * 100:.0f}%、0.20mm 以上 {np.mean(gap > .195) * 100:.0f}%、0.15mm 以上 {np.mean(gap > .145) * 100:.0f}%')
print('決まりから外れた線:', bad or 'なし'); print('ビアの数', sum(len(v) for v in V.values()))
if len(sys.argv) > 2: json.dump({n: v for n, v in R.items()}, open(sys.argv[2], 'w'))
