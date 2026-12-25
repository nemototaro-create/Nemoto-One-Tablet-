"""差動の組の中心線の結果を、2本の線に直して保存する。使い方: python3 pairs.py 結果.out"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from boardlib import *
HERE = os.path.dirname(os.path.abspath(__file__)); R = {}; cur = None
for l in open(sys.argv[1]):
    t = l.split()
    if t[0] == 'U': cur = R.setdefault(t[2][:-3], []); assert t[4] == '0', ('ぶつかり', l); continue
    if t[0] != 'J': cur.append((float(t[1]), float(t[2])))
def simp(q):
    o = [q[0]]
    for i in range(1, len(q) - 1):
        (a, b), (c, d), (e, f) = o[-1], q[i], q[i + 1]
        if abs((c - a) * (f - d) - (d - b) * (e - c)) > 1e-7: o.append(q[i])
    return o + [q[-1]]
def off(q, d):
    N = []
    for (a, b), (c, e) in zip(q, q[1:]): L = math.hypot(c - a, e - b); N.append((-(e - b) / L, (c - a) / L))
    o = [(q[0][0] + d * N[0][0], q[0][1] + d * N[0][1])]
    for i in range(1, len(q) - 1): (a, b), (c, e) = N[i-1], N[i]; k = 1 + a * c + b * e; o.append((q[i][0] + d * (a + c) / k, q[i][1] + d * (b + e) / k))
    return o + [(q[-1][0] + d * N[-1][0], q[-1][1] + d * N[-1][1])]
T, V = [], []; ln = lambda q: sum(math.dist(a, b) for a, b in zip(q, q[1:]))
for n, d in PAIRS.items():
    DV = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]; (ax, ay, u), (bx, by, v) = d['a'], d['b']; c = R[n][::-1]
    c = simp([(ax - .3 * DV[u][0], ay - .3 * DV[u][1])] + c + [(bx + .3 * DV[v][0], by + .3 * DV[v][1])]); A, B = off(c, PH), off(c, -PH); e0 = dict(d['ends']); e1 = dict(d['ends2'])
    for q in (A, B): q[0] = (q[0][0] + .3 * DV[u][0], q[0][1] + .3 * DV[u][1]); q[-1] = (q[-1][0] - .3 * DV[v][0], q[-1][1] - .3 * DV[v][1])   # 端の向きを引き出しに合わせる
    if math.dist(A[0], e0['DP']) > .02: A, B = B, A
    assert max(math.dist(A[0], e0['DP']), math.dist(B[0], e0['DM']), math.dist(A[-1], e1['DP']), math.dist(B[-1], e1['DM'])) < .02, (n, A[0], B[0], A[-1], B[-1])
    L = {'DP': ln(A), 'DM': ln(B)}
    T += [[n + '_DP', d['layer'], PW, A], [n + '_DM', d['layer'], PW, B]]
    for s, l, q in d['seg']: T.append([f'{n}_{s}', l, PW, q]); L[s] += ln(q)
    for s, l, q in d['thru']: T.append([f'{n}_{s}', l, PW, q])
    V += [[f'{n}_{s}', x, y] for s, x, y in d['via']]; print(n, {k: round(v, 2) for k, v in L.items()}, '差', round(L['DP'] - L['DM'], 2), 'mm')
json.dump(dict(tracks=[[n, l, w, [[round(x, 4), round(y, 4)] for x, y in q]] for n, l, w, q in T], vias=V), open(HERE + '/pairs.json', 'w'))
