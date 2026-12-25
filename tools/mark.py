"""基板に入れるマーク。金色 = 銅箔を出して金めっき、白 = 印刷。
place(b, 種類, cx, cy, 高さmm, 面, 金色か) を呼ぶ。座標は mm(基板全体の座標)"""
import math
import pcbnew as p
mm = p.FromMM
class Pen:
    def __init__(s, b, cx, cy, k, side='F', gold=True): s.b, s.cx, s.cy, s.k, s.m, s.side, s.gold = b, cx, cy, k, (-1 if side == 'B' else 1), side, gold
    def layers(s, gold):
        if gold and s.gold: return (p.F_Cu, p.F_Mask) if s.side == 'F' else (p.B_Cu, p.B_Mask)
        return (p.F_SilkS,) if s.side == 'F' else (p.B_SilkS,)
    def pt(s, x, y): return p.VECTOR2I(mm(s.cx + s.m * x * s.k), mm(s.cy + y * s.k))
    def line(s, pts, w, gold=True):
        for l in s.layers(gold):
            for a, c in zip(pts, pts[1:]):
                q = p.PCB_SHAPE(s.b, p.SHAPE_T_SEGMENT); q.SetLayer(l); q.SetStart(s.pt(*a)); q.SetEnd(s.pt(*c)); q.SetWidth(mm(w * s.k)); s.b.Add(q)
    def ring(s, x, y, r, w, gold=True, fill=False):
        for l in s.layers(gold):
            q = p.PCB_SHAPE(s.b, p.SHAPE_T_CIRCLE); q.SetLayer(l); q.SetCenter(s.pt(x, y)); q.SetEnd(s.pt(x + r, y)); q.SetWidth(mm(w * s.k)); q.SetFilled(fill); s.b.Add(q)
    def poly(s, pts, gold=True):
        for l in s.layers(gold):
            q = p.PCB_SHAPE(s.b, p.SHAPE_T_POLY); q.SetLayer(l); o = p.SHAPE_POLY_SET(); o.NewOutline()
            for a in pts: v = s.pt(*a); o.Append(v.x, v.y)
            q.SetPolyShape(o); q.SetFilled(True); q.SetWidth(0); s.b.Add(q)
STEM = 2.4   # 縦棒を伸ばす長さ(0 = 最初の案)
def root(n, stem=None):
    """根のマーク: T の字の幹から、配線の形をした根が伸びる。中心 (0,0)、高さ 12 + 伸ばした分"""
    e = STEM if stem is None else stem; d = e / 2; L = lambda pts, w, gold=True: n.line([(x, y + d) for x, y in pts], w, gold); R = lambda x, y: n.ring(x, y + d, .55, .4)
    L([(-3.9, -5.2 - e), (3.9, -5.2 - e)], 1.5); L([(0, -5.2 - e), (0, .3)], 1.5)
    L([(0, .3), (0, 4.6)], .62); R(0, 5.35)
    for s in (-1, 1):
        L([(0, -.1), (s * 1.95, 1.85), (s * 1.95, 3.5)], .62); R(s * 1.95, 4.25)
        L([(0, -1.2), (s * 1.1, -.1), (s * 3.1, -.1), (s * 3.9, .7), (s * 3.9, 2.0)], .62); R(s * 3.9, 2.75)
        L([(s * 1.9, -1.55), (s * 5.4, -1.55)], .3, False)
def chip(n):
    """TN チップ: IC の形の枠に T と N を組み合わせた文字"""
    for a, c in (((-4.2, -5), (4.2, -5)), ((5, -4.2), (5, 4.2)), ((4.2, 5), (-4.2, 5)), ((-5, 4.2), (-5, -4.2)), ((-4.2, -5), (-5, -4.2)), ((4.2, -5), (5, -4.2)), ((5, 4.2), (4.2, 5)), ((-5, 4.2), (-4.2, 5))): n.line([a, c], .4, False)
    for i in (-3, -1, 1, 3):
        for a, c in (((i, -5), (i, -6.1)), ((i, 5), (i, 6.1)), ((-5, i), (-6.1, i)), ((5, i), (6.1, i))): n.line([a, c], .5, False)
    n.line([(-3.4, -2.8), (3.1, -2.8)], 1.1); n.line([(-1.7, -2.8), (-1.7, 3.1)], 1.1); n.line([(-1.7, -1.2), (3.1, 3.1)], 1.0); n.line([(3.1, -2.8), (3.1, 3.1)], 1.1)
def ell(cx, cy, rx, ry, a0=0, a1=360, n=48): return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def cut(pts, other, gap):
    """白い線を、金の線と重なる所だけ切る(金の上には白を印刷できないため)"""
    fine = [(a[0] + (b[0] - a[0]) * i / 40, a[1] + (b[1] - a[1]) * i / 40) for a, b in zip(pts, pts[1:]) for i in range(41)]; runs = [[]]
    for q in fine:
        if min(math.dist(q, o) for o in other) > gap: runs[-1].append(q)
        elif runs[-1]: runs.append([])
    return [r for r in runs if len(r) > 3]
def via(n, x, y, r=.55, w=.4, gold=True): n.ring(x, y, r, w, gold)
def power(n):
    """電源ボタンの記号と T"""
    n.line(ell(0, .6, 5, 5, -52, 232), 1.0); n.line([(0, -5.4), (0, 1.2)], 1.25); n.line([(-2.6, -5.4), (2.6, -5.4)], 1.25)
def trace_n(n):
    """一筆書きの配線でできた N"""
    n.line(ell(0, 0, 6, 6), .32, False); via(n, -2.7, 3.35, .75, .5); via(n, 2.7, -3.35, .75, .5)
    n.line([(-2.7, 2.2), (-2.7, -3.1), (-2.2, -3.1), (2.2, 3.1), (2.7, 3.1), (2.7, -2.2)], 1.0)
def kamon(n):
    """家紋風: 丸の中に三つの根"""
    n.line(ell(0, 0, 5.8, 5.8), .75); n.ring(0, 0, .55, 0, True, True)
    for k in range(3):
        a = math.radians(120 * k - 90); R = lambda x, y: (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))
        n.line([R(.3, 0), R(2.0, 0), R(3.6, 0)], .75); via(n, *R(4.25, 0), .5, .36)
        for s in (-1, 1): n.line([R(1.0, 0), R(1.9, s * .95), R(2.55, s * 1.75)], .6); via(n, *R(2.95, s * 2.3), .5, .36)
def penguin(n):
    """Linux にちなんだペンギン(独自の絵)。羽は配線"""
    n.line(ell(0, .2, 3.5, 5.1), .5, False); n.line(ell(0, 2.0, 2.2, 2.5), .28, False)
    for s in (-1, 1):
        n.ring(s * 1.05, -2.75, .5, 0, False, True); n.line([(s * 4.05, -.6), (s * 4.6, .1), (s * 4.6, 1.5)], .55); via(n, s * 4.6, 2.35, .5, .36)
        n.poly([(s * .4, 5.75), (s * 2.6, 5.75), (s * 3.1, 6.6), (s * .3, 6.6)])
    n.poly([(-.85, -2.0), (.85, -2.0), (0, -.95)]); n.line([(-1.1, 1.0), (1.1, 1.0)], .55); n.line([(0, 1.0), (0, 3.3)], .55)
def fuji(n):
    """富士山と日の出。すそ野は配線"""
    n.ring(3.7, -3.9, 1.6, 0, True, True); e = math.exp(-5.1 / 1.9)
    Y = lambda x: 3 - 6.5 * (math.exp(-(x - .9) / 1.9) - e) / (1 - e)
    S = [(.9 + 5.1 * i / 24, Y(.9 + 5.1 * i / 24)) for i in range(25)]
    n.line([(-x, y) for x, y in reversed(S)] + S, .5, False); n.line([(-2.05, Y(2.05)), (-1.35, -1.25), (-.7, -.15), (0, -1.25), (.7, -.15), (1.35, -1.25), (2.05, Y(2.05))], .42, False)
    for y, x in ((3.5, 3.2), (4.6, 4.3), (5.7, 2.4)): n.line([(-x, y), (x, y)], .45); via(n, -x - .6, y, .42, .32); via(n, x + .6, y, .42, .32)
def robot(n):
    """ドット絵のロボット。頭の飾りが T"""
    for r, row in enumerate(['...#####...', '.....#.....', '..#######..', '.#########.', '.##..#..##.', '.##..#..##.', '.#########.', '...#...#...', '.#########.', '#.#######.#', '#.#.....#.#', '...##.##...']):
        for c, ch in enumerate(row):
            if ch == '#': x, y = c - 5.5, r - 6; n.poly([(x - .01, y - .01), (x + 1.01, y - .01), (x + 1.01, y + 1.01), (x - .01, y + 1.01)])
def cube(n):
    """立体の箱に T と N"""
    h = [(0, -6), (5.2, -3), (5.2, 3), (0, 6), (-5.2, 3), (-5.2, -3)]; n.line(h + h[:1], .42, False)
    for q in ((0, 6), (5.2, -3), (-5.2, -3)): n.line([(0, 0), q], .42, False)
    A = lambda u, v: (-5.2 + 5.2 * u, -3 + 3 * u + 6 * v); B = lambda u, v: (5.2 * u, 0 - 3 * u + 6 * v)
    n.line([A(.2, .22), A(.8, .22)], .8); n.line([A(.5, .22), A(.5, .8)], .8); n.line([B(.24, .8), B(.24, .2), B(.76, .8), B(.76, .2)], .8)
    n.line([(-1.5, -3), (0, -3.85), (1.5, -3), (0, -2.15), (-1.5, -3)], .4)
def sprout(n):
    """ICチップから出た芽"""
    n.line([(-.8, 1.2), (-2.7, 1.2), (-2.7, 5.4), (2.7, 5.4), (2.7, 1.2), (.8, 1.2)], .45, False)
    for y in (2.2, 3.3, 4.4):
        for s in (-1, 1): n.line([(s * 2.7, y), (s * 3.9, y)], .45, False)
    n.line([(0, 2.7), (0, -1.0)], .75); n.ring(0, 3.6, .62, .42)
    bz = lambda a, b, c, d: [tuple((1 - t) ** 3 * a[k] + 3 * (1 - t) ** 2 * t * b[k] + 3 * (1 - t) * t * t * c[k] + t ** 3 * d[k] for k in (0, 1)) for t in (i / 20 for i in range(21))]
    for s in (-1, 1): n.poly([(s * x, y) for x, y in bz((.1, -.8), (.2, -3.9), (2.0, -5.8), (5.2, -5.9)) + bz((5.2, -5.9), (5.4, -2.9), (3.2, -.7), (.1, -.8))[1:-1]])
def globe(n):
    """世界遺産にちなんだ地球と、回る配線"""
    a = math.radians(-28); O = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in ell(0, 0, 6.6, 2.1, -37, 217, 90)]
    n.line(O[4:-4], .6); via(n, *O[0], .55, .4); via(n, *O[-1], .55, .4)
    L = [(ell(0, 0, 4.3, 4.3), .45), (ell(0, 0, 1.8, 4.3), .28), ([(-4.3, 0), (4.3, 0)], .28)] + [([(-math.sqrt(4.3 ** 2 - y * y), y), (math.sqrt(4.3 ** 2 - y * y), y)], .28) for y in (-2.2, 2.2)]
    for q, w in L:
        for r in cut(q, O, .3 + w / 2 + .22): n.line(r, w, False)
KIND = dict(root=root, chip=chip, power=power, trace_n=trace_n, kamon=kamon, penguin=penguin, fuji=fuji, robot=robot, cube=cube, sprout=sprout, globe=globe)
def place(b, kind, cx, cy, h=12, side='F', gold=True): KIND[kind](Pen(b, cx, cy, h / 12, side, gold))
FACES = []
def words(b, s, cx, cy, h, face, side='F', gold=True, bold=False, w=.15, knock=False, layer=None, gap=None):
    """見た目の良い書体で文字を入れる(書体名は保存後に face() で書き込む)"""
    for l in ([layer] if layer is not None else (p.F_Cu, p.F_Mask) if gold and side == 'F' else (p.B_Cu, p.B_Mask) if gold else (p.F_SilkS,) if side == 'F' else (p.B_SilkS,)):
        q = p.PCB_TEXT(b); q.SetText(s); q.SetLayer(l); q.SetPosition(p.VECTOR2I(mm(cx), mm(cy))); q.SetTextSize(p.VECTOR2I(mm(h), mm(h))); q.SetTextThickness(mm(w)); q.SetMirrored(side == 'B'); q.SetIsKnockout(knock); b.Add(q); FACES.append((q.m_Uuid.AsString(), face, bold))
def face(path):
    """文字に書体名を付ける"""
    t = open(path).read()
    for u, f, bold in FACES:
        i = t.index(f'(uuid "{u}")'); j = t.index('(font', i); t = t[:j] + f'(font (face "{f}")' + t[j + 5:]
        if bold: k = t.index(')', t.index('(thickness', j)); t = t[:k + 1] + ' (bold yes)' + t[k + 1:]
    open(path, 'w').write(t)
