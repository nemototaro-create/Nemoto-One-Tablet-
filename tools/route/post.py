"""メモリの線を引いたあとの残り(コンデンサ、基準電圧、リセット)の配線問題を書き出す / 結果を取り込む。
  post.py export 基板 出力 | post.py save 基板 問題 結果"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ddrlib import *; import apply
P2 = HERE + '/tools/route/ddr2.json'; LY = {p.F_Cu: 0, p.In2_Cu: 1, p.B_Cu: 2}
def export(board, out_):
    b = p.LoadBoard(board); [b.Delete(t) for t in list(b.GetTracks())]; os.environ['NOPOST'] = '1'; apply.draw(b); at_ = lambda x, y: p.VECTOR2I(p.FromMM(x + OX), p.FromMM(y + OY))
    for f in b.GetFootprints():   # 決めた位置に部品を合わせる(基板を作り直さなくてもよいように)
        v = json.load(open(HERE + '/tools/ddr_parts.json')).get(f.GetReference()) if f.GetReference() in MOVE else None
        if not v: continue
        if not f.IsFlipped(): f.Flip(f.GetPosition(), p.FLIP_DIRECTION_LEFT_RIGHT)
        for a in (0, 90, 180, 270):
            f.SetOrientationDegrees(a); f.SetPosition(at_(v[0], v[1])); q = next(q for q in f.Pads() if q.GetNumber() == '1').GetPosition()
            if math.hypot(mmx(q.x) - v[4][0], mmx(q.y) - v[4][1]) < .1: break
        else: raise SystemExit('向きが合わない ' + f.GetReference())
    out = open(out_, 'w'); w = lambda *a: print(*a, file=out); w('GRID', *BOX, G); [w('ZONE', *z) for z in ZONES]; [w('PARAM', *a.split('=')) for a in sys.argv[4:]]
    ids = {}; oid = lambda n: ids.setdefault(n, len(ids) + 1); at = {}; k = 0; NC = 0
    def pad(x, y, a, c, r, l, o): nonlocal k; w('PAD', *('%.4f' % v for v in (x, y, a, c, r)), l, o, 0); k += 1; return k - 1
    done = set(); trk = list(b.GetTracks()); [done.update({(short(t.GetNetname()), round(mmx(q.x), 2), round(mmx(q.y), 2)) for q in (t.GetStart(), t.GetEnd())}) for t in trk]
    todo = []
    for f in b.GetFootprints():
        r = f.GetReference()
        if r in ('LCD1', 'BT1'): continue
        for q in f.Pads():
            x, y = mmx(q.GetPosition().x), mmx(q.GetPosition().y)
            if not (BOX[0] - 2 < x < BOX[2] + 2 and BOX[1] - 2 < y < BOX[3] + 2): continue
            n = short(q.GetNetname()) or f'{r}.{q.GetNumber()}'; s = q.GetSize(); th = q.GetAttribute() == p.PAD_ATTRIB_PTH; i = pad(x, y, p.ToMM(s.x), p.ToMM(s.y), q.GetOrientationDegrees() % 180, -1 if th else 0 if q.IsOnLayer(p.F_Cu) else 2, oid(n)); at[r, q.GetNumber()] = i
            if (n, round(x, 2), round(y, 2)) not in done and (r in MOVE or r in ('C314', 'C315', 'R303')) and n in ('GND', 'VDD_DDR'): todo.append((f'P_{r}_{q.GetNumber()}', n, i))
    vv = []
    for t in trk:
        n = short(t.GetNetname()); x1, y1 = mmx(t.GetStart().x), mmx(t.GetStart().y)
        if t.GetClass() == 'PCB_VIA':
            i = pad(x1, y1, .4, .4, 0, -1, oid(n)); vv.append((n, x1, y1, i)); continue
        x2, y2 = mmx(t.GetEnd().x), mmx(t.GetEnd().y); wd = p.ToMM(t.GetWidth()); pad((x1 + x2) / 2, (y1 + y2) / 2, math.hypot(x2 - x1, y2 - y1) + wd, wd, -math.degrees(math.atan2(y2 - y1, x2 - x1)), LY[t.GetLayer()], oid(n))
    net = lambda nm, kind, own, lay, prio, s, d: w('NET', nm, kind, own, 0, lay, prio, s, d)
    for nm, n, i in todo: net(nm, 2, oid(n), 7, 3, i, -1)
    bp = {(f.GetReference(), q.GetNumber()): (mmx(q.GetPosition().x), mmx(q.GetPosition().y)) for f in b.GetFootprints() if f.GetReference() in ('U1', 'U301') for q in f.Pads()}
    run = {}   # 端子から引き出した線をたどって、その先のビアを見つける
    for f_ in json.load(open(apply.PJ))['tracks']:
        if f_[0] == 'VREF_DDR': run[tuple(round(v, 2) for v in f_[3][0])] = f_[3][-1]
    via = {k: next(i for n, x, y, i in vv if n == 'VREF_DDR' and math.dist((x, y), run[tuple(round(v, 2) for v in bp[k])]) < .02) for k in (('U301', 'H1'), ('U301', 'M8'), ('U1', 'AB19'))}
    vr = [('U301', 'H1'), ('U301', 'M8'), ('U1', 'AB19')]
    for (r, t), c in zip(vr, ('C317', 'C316', 'C205')): w('NET', f'VR_{c}', 2, oid('VREF_DDR'), -1, 7, 1, at[c, '1'], via[r, t])
    net('VR_A', 0, oid('VREF_DDR'), 7, 2, at['C317', '1'], at['C316', '1']); net('VR_B', 0, oid('VREF_DDR'), 7, 2, at['C205', '1'], at['C316', '1'])
    out.close(); json.dump({nm: n for nm, n, i in todo}, open(out_ + '.json', 'w')); print('つなぐ端子', len(todo), '障害物', k)
def save(board, prob, res):
    J = json.load(open(prob + '.json')); R = apply.read(res); assert not [q['name'] for q in R if q['bad']], [q['name'] for q in R if q['bad']]; out, vias = [], []
    old = {(n, round(x, 2), round(y, 2)) for n, x, y in json.load(open(apply.PJ))['vias']}
    for q in R:
        n = J.get(q['name'], 'VREF_DDR'); S, V = apply.pieces(q['runs'][0]); end = q['runs'][0][-1]
        for l, pts in S: out.append([n, l, .11 if l == 1 else .15 if n != 'VREF_DDR' and False else .12 if not all(apply.inz(*a) for a in pts) else .10, [[round(x, 4), round(y, 4)] for x, y in apply.simplify(pts)]])
        for x, y in V:
            if (n, round(x, 2), round(y, 2)) not in old: old.add((n, round(x, 2), round(y, 2))); vias.append([n, round(x, 4), round(y, 4)])
    json.dump(dict(tracks=out, vias=vias), open(P2, 'w'), separators=(',', ':')); print('追加: 線', len(out), 'ビア', len(vias))
if __name__ == '__main__': {'export': export, 'save': save}[sys.argv[1]](*sys.argv[2:4], *([sys.argv[4]] if sys.argv[1] == 'save' else []))
