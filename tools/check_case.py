"""最終版の基板の部品1つずつを箱とみなし、ケースの各部品までのすき間を測るための点を書き出す / 結果を読む。
  check_case.py export 基板 点.txt | check_case.py read 点.txt 結果.out 物の名前
回路のつながりの一覧(kicad-cli sch export netlist の出力)の場所は、環境変数 NET で渡す"""
import sys, os, json, contextlib, io
mode = sys.argv[1]; Pt = sys.argv[-1] if mode == 'export' else sys.argv[2]
if mode == 'export':
    src = open('tools/check7.py').read(); sys.argv = ['check7', sys.argv[2], os.environ.get('NET', 'net.net')]
    with contextlib.redirect_stdout(io.StringIO()): exec(src)
    nf = 0; tag = []; out = open(Pt, 'w')
    for r, f in F.items():
        if r in ('LCD1', 'BT1') or not H.get(r): continue
        fab = [bb(g.GetBoundingBox()) for g in f.GraphicalItems() if g.GetClass() == 'PCB_SHAPE' and g.GetLayerName() in ('F.Fab', 'B.Fab')] or [bb(q.GetBoundingBox()) for q in f.Pads()]
        c = [min(q[0] for q in fab), min(q[1] for q in fab), max(q[2] for q in fab), max(q[3] for q in fab)]; h = H[r]; nf += not any(g.GetClass() == 'PCB_SHAPE' and g.GetLayerName() in ('F.Fab', 'B.Fab') for g in f.GraphicalItems()); d0, d1 = (8.1 - h, 8.1) if f.IsFlipped() else (9.7, 9.7 + h)
        n = lambda a, b: max(2, int((b - a) / .8) + 2)
        for i in range(n(c[0], c[2])):
            for j in range(n(c[1], c[3])):
                x = c[0] + (c[2] - c[0]) * i / (n(c[0], c[2]) - 1); y = c[1] + (c[3] - c[1]) * j / (n(c[1], c[3]) - 1)
                for d in (d0 + .02 if d0 > 9 else d0, d1 if d0 > 9 else d1 - .02): print('%.3f %.3f %.3f' % (82.45 - x, d, 55.3 - y), file=out); tag.append((r, round(x, 2), round(y, 2), round(d, 2)))
    json.dump(tag, open(Pt + '.json', 'w')); print('部品の外形の線がないもの', nf, ' 部品', len({t[0] for t in tag}), '点', len(tag))
else:
    T = json.load(open(Pt + '.json')); V = [float(l.split()[0]) for l in open(sys.argv[3]) if l.strip() and l[0] not in '#%']; assert len(T) == len(V), (len(T), len(V)); m = {}
    for t, v in zip(T, V):
        if v < m.get(t[0], (9e9,))[0]: m[t[0]] = (round(v, 2), t[1:])
    L = sorted((v, r) for r, v in m.items()); print(sys.argv[4], ' 近い順', L[:7])
