"""製造用データ(ガーバーと穴のデータ)を、基板ファイルとは別に読み直して照らし合わせる。
使い方: KiCadのpython tools/check_gerber.py 基板.kicad_pcb ガーバーのフォルダ 出力.svg
調べること: 穴の数と位置と太さ / 銅の層ごとの端子・ビアの位置と網の名前 / 外形。最後に6つの銅の層の絵を出す。"""
import sys, re, os, collections
import pcbnew as p

board, folder, out = sys.argv[1:4]
b = p.LoadBoard(board); mm = p.ToMM; R = lambda v: round(v, 3)
at = lambda q: (R(mm(q.x)), R(-mm(q.y)))
bad = 0


def report(name, ok, text):
    global bad
    bad += not ok; print('合格' if ok else '不一致', name, text)


# ---- 穴 ----
def drill(path):
    tool, cur, L = {}, None, []
    for s in open(path):
        if m := re.match(r'T(\d+)C([\d.]+)', s): tool[m[1]] = float(m[2])
        elif m := re.match(r'T(\d+)\s*$', s): cur = tool.get(m[1])
        elif 'G85' in s:
            a = [float(x) for x in re.findall(r'[XY](-?[\d.]+)', s)]; L.append((R((a[0] + a[2]) / 2), R((a[1] + a[3]) / 2), cur))
        elif m := re.match(r'X(-?[\d.]+)Y(-?[\d.]+)', s): L.append((R(float(m[1])), R(float(m[2])), cur))
    return collections.Counter(L)


vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']; pads = [q for f in b.GetFootprints() for q in f.Pads()]
hole = lambda q: (*at(q.GetPosition()), R(min(mm(q.GetDrillSize().x), mm(q.GetDrillSize().y))))
want = {'PTH': collections.Counter([(*at(v.GetPosition()), R(mm(v.GetDrillValue()))) for v in vias] + [hole(q) for q in pads if q.GetAttribute() == p.PAD_ATTRIB_PTH]),
        'NPTH': collections.Counter(hole(q) for q in pads if q.GetAttribute() == p.PAD_ATTRIB_NPTH)}
for k, w in want.items():
    g = drill(f'{folder}/linux-pc-{k}.drl'); near = 0
    miss = list((w - g).elements()); extra = list((g - w).elements())
    # 長い穴は、溝として書かれると中心の丸めが 0.001mm ずれることがある
    for m in miss[:]:
        e = next((e for e in extra if abs(e[0] - m[0]) < .003 and abs(e[1] - m[1]) < .003 and abs(e[2] - m[2]) < .003), None)
        if e: miss.remove(m); extra.remove(e)
    report(f'穴 {k}', not miss and not extra, f'基板 {sum(w.values())}個 / データ {sum(g.values())}個 / 足りない {miss[:4]} 余り {extra[:4]}  太さ {sorted(collections.Counter(x[2] for x in g.elements()).items())}')


# ---- ガーバー ----
class Gerber:
    def __init__(s, path):
        t = open(path, encoding='utf-8').read(); s.ap = {}; s.flash = []; s.draw = []; s.regions = []; s.ops = []; s.nets = set()
        x = y = 0; ap = None; net = None; dark = True; region = None; mode = 1
        t = re.sub(r'%AM.*?%', '', t, flags=re.S)
        for c in re.findall(r'%[^%]*%|[^*%\n]+\*', t):
            if c[0] == '%':
                c = c[1:-1]
                if m := re.match(r'ADD(\d+)([A-Za-z]+),?([^*]*)', c): s.ap[m[1]] = (m[2], [float(v) for v in m[3].split('X') if v])
                elif c.startswith('TO.N,'): net = re.sub(r'\\u([0-9A-Fa-f]{4})', lambda h: chr(int(h[1], 16)), c[5:].rstrip('*'))
                elif c.startswith('TD'): net = None
                elif c.startswith('LP'): dark = c[2] == 'D'
                continue
            c = c.rstrip('*')
            if m := re.match(r'D(\d{2,})$', c): ap = m[1]; continue
            if c == 'G36': region = []; continue
            if c == 'G37':
                s.ops.append(('R', region, dark)); s.regions.append(region); region = None; continue
            if m := re.match(r'G0?([123])(?=[XYIJD]|$)', c): mode = int(m[1])
            m = re.search(r'(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?D0([123])$', c)
            if not m or c.startswith('G04'): continue
            nx = int(m[1]) / 1e6 if m[1] else x; ny = int(m[2]) / 1e6 if m[2] else y; d = m[5]
            if d == '3': s.flash.append((R(nx), R(ny), net)); s.ops.append(('F', nx, ny, ap, dark)); s.nets.add(net)
            elif d == '1':
                arc = (int(m[3] or 0) / 1e6, int(m[4] or 0) / 1e6, mode) if mode > 1 else None
                if region is None: s.ops.append(('D', x, y, nx, ny, ap, dark, arc)); s.draw.append((x, y, nx, ny)); s.nets.add(net)
                else: region[-1].append((nx, ny))
            elif region is not None: region.append([(nx, ny)])
            x, y = nx, ny

    def svg(s, color, bg):
        o = []; f = lambda v: f'{v:.3f}'.rstrip('0').rstrip('.')
        for q in s.ops:
            col = color if q[-1 if q[0] != 'D' else 6] else bg
            if q[0] == 'R': o.append(f'<path fill="{col}" d="' + ''.join('M' + 'L'.join(f'{f(a)} {f(-c)}' for a, c in k) + 'Z' for k in q[1]) + '"/>')
            elif q[0] == 'D':
                w = s.ap[q[5]][1][0]; a = 'L'
                if q[7]: r = (q[7][0] ** 2 + q[7][1] ** 2) ** .5; a = f'A{f(r)} {f(r)} 0 0 {int(q[7][2] == 2)} '
                o.append(f'<path fill="none" stroke="{col}" stroke-width="{f(w)}" stroke-linecap="round" d="M{f(q[1])} {f(-q[2])}{a}{f(q[3])} {f(-q[4])}"/>')
            else:
                k, a = s.ap[q[3]]; X, Y = q[1], -q[2]
                if k == 'C': o.append(f'<circle cx="{f(X)}" cy="{f(Y)}" r="{f(a[0] / 2)}" fill="{col}"/>')
                elif k in 'RO': o.append(f'<rect x="{f(X - a[0] / 2)}" y="{f(Y - a[1] / 2)}" width="{f(a[0])}" height="{f(a[1])}" rx="{f(min(a[:2]) / 2 if k == "O" else 0)}" fill="{col}"/>')
                elif k == 'RoundRect': o.append(f'<polygon points="' + ' '.join(f'{f(X + a[i])},{f(Y - a[i + 1])}' for i in (1, 3, 5, 7)) + f'" fill="{col}" stroke="{col}" stroke-width="{f(2 * a[0])}" stroke-linejoin="round"/>')
                else: raise SystemExit(f'知らない形 {k}')
        return ''.join(o)


LAYERS = (('F_Cu', p.F_Cu, '1層目(表)信号', '#c8781e'), ('GND1', p.In1_Cu, '2層目 GND', '#4d8c57'), ('SIG2', p.In2_Cu, '3層目 信号と電源', '#b5539c'),
          ('PWR', p.In3_Cu, '4層目 電源の面', '#c0504d'), ('GND2', p.In4_Cu, '5層目 GND', '#4d8c57'), ('B_Cu', p.B_Cu, '6層目(裏)信号', '#3a6fb5'))
pic = []; clean = lambda n: n.strip()
for i, (name, layer, title, color) in enumerate(LAYERS):
    g = Gerber(f'{folder}/linux-pc-{name}.gbr'); have = {}
    for x, y, n in g.flash: have.setdefault((x, y), set()).add(n)
    miss = wrong = count = 0
    for it in [q for q in pads if q.IsOnLayer(layer) and q.GetAttribute() != p.PAD_ATTRIB_NPTH and (layer in (p.F_Cu, p.B_Cu) or q.FlashLayer(layer))] + vias:
        c = at(it.GetPosition()); got = next((have[k] for k in ((R(c[0] + dx), R(c[1] + dy)) for dx in (0, .001, -.001) for dy in (0, .001, -.001)) if k in have), None); count += 1
        if got is None: miss += 1; print('   なし', name, it.GetClass(), c, it.GetNetname()) if miss < 4 else 0
        elif it.GetNetname() and it.GetNetname() not in got: wrong += 1; print('   網が違う', name, c, it.GetNetname(), got) if wrong < 4 else 0
    nb = {t.GetNetname() for t in b.GetTracks() if t.GetClass() != 'PCB_VIA' and t.GetLayer() == layer}; lost = nb - g.nets
    report(f'銅 {name}', not (miss or wrong or lost), f'端子とビア {count}個: 見つからない {miss}、網の違い {wrong} / 線の網 {len(nb)}: 抜け {sorted(lost)[:4]} / 塗りつぶし {len(g.regions)}')
    pic.append(f'<g transform="translate({-50 + i % 3 * 106 + 4} {-50 + i // 3 * 92 + 10})"><rect x="50" y="50" width="100" height="80" rx="3" fill="#fbf8f2" stroke="#444" stroke-width=".25"/>{g.svg(color, "#fbf8f2")}<text x="50" y="47.5" font-size="4.6" font-family="Hiragino Sans" fill="#222">{title}</text></g>')
e = Gerber(f'{folder}/linux-pc-Edge_Cuts.gbr'); X = [v for d in e.draw for v in (d[0], d[2])]; Y = [v for d in e.draw for v in (d[1], d[3])]
size = R(max(X) - min(X)), R(max(Y) - min(Y)); ends = collections.Counter((R(a), R(c)) for d in e.draw for a, c in (d[:2], d[2:]))
report('外形', size == (100, 80) and all(n == 2 for n in ends.values()), f'{size[0]} × {size[1]}mm / 線の端がすべてつながっている: {all(n == 2 for n in ends.values())}')
names = [f for f in sorted(os.listdir(folder)) if f.endswith('.gbr') and 'map' not in f]
report('層の数', len(names) == 13, ', '.join(n[9:-4] for n in names))
open(out, 'w', encoding='utf-8').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 188" width="2560" height="1504"><rect width="320" height="188" fill="#fff"/>{"".join(pic)}</svg>')
print('結果:', 'すべて合格' if not bad else f'不一致 {bad}件'); sys.exit(bool(bad))
