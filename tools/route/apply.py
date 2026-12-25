"""配線プログラムの結果を基板に移す。
  python3 apply.py save 基板 問題.txt 結果.out   → tools/route/ddr.json と tools/swap.json を書く
  finish.py からは draw(b) を呼んで、線とビアを描く"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ddrlib import *
PJ = HERE + '/tools/route/ddr.json'; inz = lambda x, y: any(a - 1e-6 <= x <= c + 1e-6 and b - 1e-6 <= y <= d + 1e-6 for a, b, c, d in ZONES)
def simplify(pts):
    o = [pts[0]]
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = o[-1], pts[i], pts[i + 1]
        if abs((x1 - x0) * (y2 - y1) - (y1 - y0) * (x2 - x1)) > 1e-7 or (x1 - x0) * (x2 - x1) + (y1 - y0) * (y2 - y1) < 0: o.append(pts[i])
    return o + ([pts[-1]] if len(pts) > 1 else [])
def offset(pts, d):
    """折れ線を左右に d だけずらす"""
    n = len(pts); N = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]): L = math.hypot(x1 - x0, y1 - y0); N.append((-(y1 - y0) / L, (x1 - x0) / L))
    o = [(pts[0][0] + d * N[0][0], pts[0][1] + d * N[0][1])]
    for i in range(1, n - 1): (a, b_), (c, e) = N[i-1], N[i]; k = 1 + a * c + b_ * e; o.append((pts[i][0] + d * (a + c) / k, pts[i][1] + d * (b_ + e) / k))
    return o + [(pts[-1][0] + d * N[-1][0], pts[-1][1] + d * N[-1][1])]
def read(fn):
    R = []
    for l in open(fn):
        t = l.split()
        if t[0] == 'NET': R.append(dict(name=t[1], kind=int(t[2]), slot=int(t[3]), end=int(t[4]), bad=int(t[5]), runs=[[]])); continue
        if t[0] == 'J': R[-1]['runs'].append([]); continue
        R[-1]['runs'][-1].append((int(t[0]), float(t[1]), float(t[2])))
    return R
def pieces(run):
    """同じ層の折れ線と、ビアの位置に分ける"""
    S, V, cur = [], [], [run[0]]
    for a, c in zip(run, run[1:]):
        if a[0] != c[0]: S.append(cur); V.append((c[1], c[2])); cur = [c]
        else: cur.append(c)
    S.append(cur); return [(s[0][0], [q[1:] for q in s]) for s in S if len(s) > 1], V
def save(board, prob, res):
    b = p.LoadBoard(board); F = {f.GetReference(): f for f in b.GetFootprints()}; J = json.load(open(prob + '.json')); R = read(res); assert not [q['name'] for q in R if q['bad']], [q['name'] for q in R if q['bad']]
    net = lambda r, n: next(short(q.GetNetname()) for q in F[r].Pads() if q.GetNumber() == n)
    # メモリの端子番号 → メモリ側のデータ番号
    sys.path.insert(0, HERE + '/tools'); import kigen as k; sym = {q[1]: int(q[2][2:]) for q in k.pins(k.flat('Memory_RAM', 'MT41K256M16TW')) if q[2].startswith('DQ') and q[2][2:].isdigit()}; assert len(sym) == 16, sym
    dq, ac, out, vias = {}, [None] * 24, [], []
    def track(n, l, pts, w):   # 線の太さが変わるところで区切る
        out.append([n, l, w, [[round(x, 4), round(y, 4)] for x, y in simplify(pts)]])
    def run(n, r):
        S, V = pieces(r); vias.extend([n, round(x, 4), round(y, 4)] for x, y in V)
        for l, pts in S:
            if l == 1: track(n, l, pts, .11); continue
            cur = [pts[0]]; z0 = None
            for a, c in zip(pts, pts[1:]):
                z = inz(*a) and inz(*c)
                if z0 is not None and z != z0: track(n, l, cur, .10 if z0 else .12); cur = [a]
                cur.append(c); z0 = z
            track(n, l, cur, .10 if z0 else .12)
    for q in R:
        n = q['name']
        if q['kind'] == 1:
            d = PAIRS[n]; c = simplify([k[1:] for k in q['runs'][0]]); c0, c1 = c[0], c[-1]; s0 = {s: pts[-1] for s, l, pts in d['seg'][:4] if l == d['layer'] and math.dist(pts[-1], c0) < .13}
            DV = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]; u, v = DV[d['start'][2]], DV[d['end'][2]]; c = [(c[0][0] - .3 * u[0], c[0][1] - .3 * u[1])] + c + [(c[-1][0] + .3 * v[0], c[-1][1] + .3 * v[1])]
            fix = lambda q: [(q[0][0] + .3 * u[0], q[0][1] + .3 * u[1])] + q[1:-1] + [(q[-1][0] - .3 * v[0], q[-1][1] - .3 * v[1])]   # 端の向きを、手で決めた引き出しに合わせる
            A, B = fix(offset(c, W2)), fix(offset(c, -W2))
            if math.dist(A[0], s0['N']) > .01: A, B = B, A
            assert math.dist(A[0], s0['N']) < .01 and math.dist(B[0], s0['P']) < .01, (n, A[0], B[0], s0)
            ends = {s: pts[0] for s, l, pts in d['seg'] if l == d['layer'] and math.dist(pts[0], c1) < .13}; assert math.dist(A[-1], ends['N']) < .01 and math.dist(B[-1], ends['P']) < .01, (n, A[-1], B[-1], ends)
            A[0], B[0], A[-1], B[-1] = s0['N'], s0['P'], ends['N'], ends['P']
            track(n + '_N', d['layer'], A, .10); track(n + '_P', d['layer'], B, .10)
            for s, l, pts in d['seg']: track(f'{n}_{s}', l, pts, .10)
            vias.extend([f'{n}_{s}', x, y] for s, x, y in d['via'])
        elif n.startswith('DDR_DQ') and q['kind'] == 0:
            if 'DQM' not in n: dq[str(sym[J['pads'][str(q['end'])][1]])] = int(n[6:])
            run(n, q['runs'][0])
        elif n.startswith('AC_'): a = n[3:]; ac[q['slot']] = a; run('DDR_' + a, q['runs'][0]); run('MEM_' + a, q['runs'][1])
        elif n.startswith('V_'): r = n.split('_')[1:]; run(net(*r) if len(r) == 2 else 'GND', q['runs'][0])
        elif n in ('ZQ1', 'ZQ2', 'CKE_R', 'RST', 'RST_R'): run({'ZQ1': 'DDR_ZQ', 'ZQ2': 'MEM_ZQ', 'CKE_R': 'MEM_CKE'}.get(n, 'DDR_RESETN'), q['runs'][0])
        else: raise SystemExit('わからない線 ' + n)
    assert sorted(dq.values()) == list(range(16)) and None not in ac; lane = [dq['0'] // 8, dq['8'] // 8]
    json.dump(dict(tracks=out, vias=vias), open(PJ, 'w'), separators=(',', ':')); json.dump(dict(lane=lane, dq={str(i): dq[str(i)] for i in range(16)}, ac=ac), open(HERE + '/tools/swap.json', 'w'), indent=1); print('保存: 線', len(out), 'ビア', len(vias), '並び', dq, ac)
def draw(b):
    if not os.path.exists(PJ): return
    D = json.load(open(PJ)); q2 = PJ.replace('ddr.json', 'ddr2.json'); full = {}
    if os.path.exists(q2): E = json.load(open(q2)); D = {k: D[k] + E[k] for k in D}
    if os.environ.get('NOPOST') and os.path.exists(q2): D = json.load(open(PJ))
    for nm in ('pairs.json', 'board.json'):   # 差動の組と、基板全体の配線
        q3 = PJ.replace('ddr.json', nm)
        if os.path.exists(q3) and nm not in os.environ.get('SKIP', ''): E = json.load(open(q3)); D = {k: D[k] + E.get(k, []) for k in D}
    full = {}; mm = p.FromMM; V = lambda x, y: p.VECTOR2I(mm(x + OX), mm(y + OY)); L = [p.F_Cu, p.In2_Cu, p.B_Cu]
    for f in b.GetFootprints():
        for q in f.Pads(): full[short(q.GetNetname())] = q.GetNet()
    for n, l, w, pts in D['tracks']:
        for a, c in zip(pts, pts[1:]): t = p.PCB_TRACK(b); t.SetLayer(L[l]); t.SetNet(full[n]); t.SetWidth(mm(w)); t.SetStart(V(*a)); t.SetEnd(V(*c)); b.Add(t)
    for n, x, y, *_ in D['vias']: v = p.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetNet(full[n]); v.SetWidth(mm(.4)); v.SetDrill(mm(.2)); v.SetLayerPair(p.F_Cu, p.B_Cu); b.Add(v)
if __name__ == '__main__': save(*sys.argv[2:5])
