"""使い方: python3 export.py 基板 出力 joint|fixed [PARAM...]   joint=データ線の並びと抵抗の割り当ても同時に探す"""
import sys, math; sys.path.insert(0, __file__.rsplit('/', 1)[0]); from ddrlib import *
b = p.LoadBoard(sys.argv[1]); F = {f.GetReference(): f for f in b.GetFootprints()}; out = open(sys.argv[2], 'w'); joint = sys.argv[3] == 'joint'
w = lambda *a: print(*a, file=out); w('GRID', *BOX, G); [w('ZONE', *z) for z in ZONES]
for a in sys.argv[4:]: w('PARAM', *a.split('='))
ids = {}; oid = lambda n: ids.setdefault(n, len(ids) + 1); pads = []; at = {}
lay = lambda q: 0 if q.IsOnLayer(p.F_Cu) else 2
def pad(x, y, wd, h, r, l, own, grp=0): pads.append((x, y, wd, h, r, l, own, grp)); return len(pads) - 1
pairnet = {f'{k}_{s}': k for k in PAIRS for s in 'NP'}
MB = {'DDR_DQ%d' % i: 1 + i // 8 for i in range(16)}
for r, f in F.items():
    if r in MOVE or r in ('LCD1', 'BT1'): continue
    for q in f.Pads():
        x, y = mmx(q.GetPosition().x), mmx(q.GetPosition().y)
        if not (BOX[0] - 2 < x < BOX[2] + 2 and BOX[1] - 2 < y < BOX[3] + 2): continue
        s = q.GetSize(); hole = q.GetDrillSize().x > 0; n = short(q.GetNetname()) or f'{r}.{q.GetNumber()}'; o = pairnet.get(n, n); grp = 0; key = (r, q.GetNumber())
        if joint and r == 'U301' and n in MB: grp = MB[n]; o = f'mem.{q.GetNumber()}'
        if joint and r.startswith('RN30'): o = f'{r}.{q.GetNumber()}'
        rot = (q.GetOrientationDegrees()) % 180
        at[key] = pad(round(x, 4), round(y, 4), p.ToMM(s.x), p.ToMM(s.y), rot, -1 if hole and q.GetAttribute() == p.PAD_ATTRIB_PTH else lay(q), oid(o), grp)
for k, d in PAIRS.items():
    for s, l, pts in d['seg']:
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]): pad((x1 + x2) / 2, (y1 + y2) / 2, math.hypot(x2 - x1, y2 - y1) + .1, .1, -math.degrees(math.atan2(y2 - y1, x2 - x1)), l, oid(k))
    for s, x, y in d['via']: pad(x, y, .4, .4, 0, -1, oid(k))
for q in pads: w('PAD', *('%.4f' % v for v in q[:5]), *q[5:])
num = lambda r: {short(q.GetNetname()): (r, q.GetNumber()) for q in F[r].Pads() if q.GetNetname()}
U, M = num('U1'), num('U301')
if joint:
    for i in range(1, 7):
        for a, c in zip('8765', '1234'): w('SLOT', at[(f'RN30{i}', a)], at[(f'RN30{i}', c)])
def net(name, kind, own, grp, layers, prio, src, dst, *ex): w('NET', name, kind, own, grp, layers, prio, src, dst, *ex)
for k, d in PAIRS.items(): net(k, 1, oid(k), 0, 1 << d['layer'], 0, -1, -1, *d['start'], *d['end'], d['layer'])
for i in range(16): n = f'DDR_DQ{i}'; g = 1 + i // 8; net(n, 0, oid(n), g if joint else 0, 2 if i < 8 else 1, 2, at[U[n]], -1 if joint else at[M[n]])
for i in range(2): n = f'DDR_DQM{i}'; net(n, 0, oid(n), 0, 2 if i == 0 else 1, 2, at[U[n]], at[M[n]])
ACL = int(os.environ.get('ACL', 4))
for a in AC:
    if joint: net('AC_' + a, 3, oid('DDR_' + a), 0, ACL, 4, at[U['DDR_' + a]], at[M['MEM_' + a]])
if joint:   # メモリ側の端子は、通る抵抗が決まるまで CPU 側と同じ網として扱う
    pass
res = lambda r, n: at[next((r, q.GetNumber()) for q in F[r].Pads() if short(q.GetNetname()) == n)]
net('ZQ1', 0, oid('DDR_ZQ'), 0, 1, 1, at[U['DDR_ZQ']], res('R201', 'DDR_ZQ')); net('ZQ2', 0, oid('MEM_ZQ'), 0, 1, 1, at[M['MEM_ZQ']], res('R302', 'MEM_ZQ'))
net('CKE_R', 0, oid('MEM_CKE'), 0, 1, 1, at[M['MEM_CKE']], res('R304', 'MEM_CKE'))
net('RST', 0, oid('DDR_RESETN'), 0, 6, 6, at[U['DDR_RESETN']], at[M['DDR_RESETN']]); net('RST_R', 0, oid('DDR_RESETN'), 0, 1, 6, at[M['DDR_RESETN']], res('R303', 'DDR_RESETN'))
L = 'A B C D E F G H J K L M N P R T U V W Y AA AB'.split()
for r in ('U301', 'U1'):
    for q in F[r].Pads():
        n, t = short(q.GetNetname()), q.GetNumber()
        if n in ('GND', 'VDD_DDR', 'VREF_DDR') and (r == 'U301' or int(t.lstrip('ABCDEFGHJKLMNPRTUVWY')) >= 16): net(f'V_{r}_{t}', 2, oid(n), 0, 7, 5, at[(r, t)], -1)
for r in ('R201', 'R302', 'R304'): net(f'V_{r}', 2, oid('GND'), 0, 7, 5, res(r, 'GND'), -1)
mmps = 6.14
for k, d in PAIRS.items():   # 引き出し部分の遅れ(N と P の平均)
    v = 0
    for s, l, pts in d['seg']:
        for a, c in zip(pts, pts[1:]): L_ = math.dist(a, c) - (max(0, max(a[0], c[0]) - 71.5) if k == 'DDR_CK' and l == 2 and max(a[0], c[0]) > 71.5 else 0); v += L_ * (6.89 if l == 1 else 6.14)   # CK の終端抵抗への枝は数えない
    v += 7 * sum(.70 if d['layer'] == 1 else 1.53 for q in d['via']); w('FAN', k, '%.2f' % (v / 2)); print(k, '引き出し %.1f ps' % (v / 2))
for g, n0 in ((0, 0), (1, 8)):   # データ: DQS に対して ±1.016mm。そろえるのは ±0.45mm まで
    k = mmps if g else 6.89
    for i in range(8): w('TG', g, f'DDR_DQ{n0+i}', -.9 * k, 0, 0)
    w('TG', g, f'DDR_DQM{g}', -.9 * k, 0, 0); w('TG', g, f'DDR_DQS{g}', -.6 * k, -.3 * k, 0)
for a in AC: w('TG', 2, 'AC_' + a, -.95 * mmps, -.1 * mmps, .1 * mmps)   # 制御線: クロックより 0〜1.016mm 短い
w('TG', 2, 'DDR_CK', 0, .1 * mmps, 0)
out.close(); json.dump({'pads': {str(i): k for k, i in ((list(k), i) for k, i in at.items())} if 0 else {str(i): list(k) for k, i in at.items()}, 'slots': [[f'RN30{i}', a] for i in range(1, 7) for a in '8765']}, open(sys.argv[2] + '.json', 'w'))
