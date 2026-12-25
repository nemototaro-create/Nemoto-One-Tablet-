"""配置済みの基板に、外形・文字・グランド面・層構成を加えて仕上げる。
使い方: python3 finish.py 配置済み.kicad_pcb 出力.kicad_pcb"""
import sys, os, re, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew as p, mark
HERE = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/..'); W_, H_, OX, OY = 100.0, 80.0, 50.0, 50.0; OUT = sys.argv[2]
mm = p.FromMM; V = lambda x, y: p.VECTOR2I(mm(x + OX), mm(y + OY))
b = p.LoadBoard(sys.argv[1]); placed = json.load(open(sys.argv[1] + '.side')); F = {f.GetReference(): f for f in b.GetFootprints()}
nets = {str(n): x for n, x in b.GetNetsByName().items()}

# ───── 外形・文字・グランド面 ─────
def seg(l, x1, y1, x2, y2, w=.1):
    q = p.PCB_SHAPE(b, p.SHAPE_T_SEGMENT); q.SetLayer(l); q.SetStart(V(x1, y1)); q.SetEnd(V(x2, y2)); q.SetWidth(mm(w)); b.Add(q)
def arc(l, cx, cz, a, r=3, w=.1):
    q = p.PCB_SHAPE(b, p.SHAPE_T_ARC); q.SetLayer(l); f = lambda t_: V(cx + r * math.cos(math.radians(t_)), cz + r * math.sin(math.radians(t_))); q.SetArcGeometry(f(a), f(a + 45), f(a + 90)); q.SetWidth(mm(w)); b.Add(q)
E = p.Edge_Cuts
seg(E, 3, 0, 97, 0); seg(E, 100, 3, 100, 77); seg(E, 97, 80, 3, 80); seg(E, 0, 77, 0, 3); arc(E, 3, 3, 180); arc(E, 97, 3, 270); arc(E, 97, 77, 0); arc(E, 3, 77, 90)
def text(s, x, y, h=1., a=0, side='F', bold=False, just=None, w=None):
    q = p.PCB_TEXT(b); q.SetText(s); q.SetLayer(p.F_SilkS if side == 'F' else p.B_SilkS); q.SetPosition(V(x, y)); q.SetTextSize(p.VECTOR2I(mm(h), mm(h))); q.SetTextThickness(mm(w or h * (.2 if bold else .15))); q.SetTextAngleDegrees(a)
    if side == 'B': q.SetMirrored(True)
    if just: q.SetHorizJustify(just)
    b.Add(q); return q
big = {r for r in F if r != 'BT1' and (r[0] in 'UJ' or r.startswith(('SW', 'LS')) or r[0] == 'Y')}
# 文字を置いてよい場所の管理
boxes = {'F': [], 'B': []}
def bb(q): return [p.ToMM(v) - o for v, o in ((q.GetLeft(), OX), (q.GetTop(), OY), (q.GetRight(), OX), (q.GetBottom(), OY))]
for r, f in F.items():
    if r in ('LCD1', 'BT1'): continue
    s = placed[r]; c = f.GetCourtyard(p.F_CrtYd if s == 'F' else p.B_CrtYd); boxes[s].append(bb(c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)))
    for pad in f.Pads():
        if pad.GetAttribute() != p.PAD_ATTRIB_SMD and p.ToMM(pad.GetDrillSize().x) > .4: boxes['B' if s == 'F' else 'F'].append(bb(pad.GetBoundingBox()))
    for q in list(f.GraphicalItems()):   # 基板の端からはみ出す枠線は印刷できないので外す
        if q.GetLayer() == p.F_SilkS:
            c = bb(q.GetBoundingBox())
            if c[0] < .25 or c[1] < .25 or c[2] > W_ - .25 or c[3] > H_ - .25: q.SetLayer(p.F_Fab)
            else: boxes['F'].append(c)
def free(q, x, y, side='F', gap=.12, rad=12):
    """文字を (x,y) に一番近い空き場所へ動かす"""
    c = bb(q.GetBoundingBox()); o = q.GetPosition(); X, Y = p.ToMM(o.x) - OX, p.ToMM(o.y) - OY; cx, cy = (c[0] + c[2]) / 2 - X, (c[1] + c[3]) / 2 - Y; hw, hh = (c[2] - c[0]) / 2 + gap, (c[3] - c[1]) / 2 + gap
    for d, i, j in OFF:
        if d > rad: break
        u, v = x + i, y + j
        if u - hw < .4 or v - hh < .4 or u + hw > W_ - .4 or v + hh > H_ - .4: continue
        if any(u - hw < k_[2] and u + hw > k_[0] and v - hh < k_[3] and v + hh > k_[1] for k_ in boxes[side]): continue
        q.SetPosition(V(u - cx, v - cy)); boxes[side].append([u - hw, v - hh, u + hw, v + hh]); return True
    return False
OFF = sorted((math.hypot(i, j) * .25, i * .25, j * .25) for i in range(-60, 61) for j in range(-60, 61))
def label(s, x, y, h=1., a=0, side='F', bold=True, rad=12):
    q = text(s, x, y, h, a, side, bold); ok = free(q, x, y, side, rad=rad)
    if not ok: b.Remove(q); print('文字の置き場所なし:', s)
exec(open(HERE + '/tools/silk.py').read())
c = bb(F['U901'].GetBoundingBox(False)); boxes['B'].append([c[0] - .4, c[1] - .4, c[2] + .4, c[3] + .4])
for r, f in sorted(F.items(), key=lambda q: -q[1].GetArea() if hasattr(q[1], 'GetArea') else 0):
    q = f.Reference(); f.Value().SetVisible(False); q.SetTextAngleDegrees(0); lost = False
    if r in big and not r.startswith(('H', 'FID')):
        q.SetTextSize(p.VECTOR2I(mm(.8), mm(.8))); q.SetTextThickness(mm(.12)); o = f.GetPosition(); c = bb(f.GetBoundingBox(False)); q.SetPosition(o)
        lost = not free(q, c[0] + 1.2, c[1] - .7, placed[r], rad=9)
    if r not in big or r.startswith(('H', 'FID')) or lost: q.SetLayer(p.F_Fab if placed[r] == 'F' else p.B_Fab); q.SetTextSize(p.VECTOR2I(mm(.4), mm(.4))); q.SetTextThickness(mm(.06)); q.SetPosition(f.GetPosition())
def zone(l, n, pts, pr=0, name=''):
    z = p.ZONE(b); z.SetLayer(l); z.SetNet(nets[n]); o = p.SHAPE_POLY_SET(); o.NewOutline()
    for x, y in pts: o.Append(mm(x + OX), mm(y + OY))
    z.AddPolygon(o.Outline(0)); z.SetLocalClearance(mm(.15)); z.SetMinThickness(mm(.15)); z.SetAssignedPriority(pr); z.SetZoneName(name); z.SetPadConnection(p.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(.2)); z.SetThermalReliefSpokeWidth(mm(.25)); b.Add(z)
full = [(.4, .4), (W_ - .4, .4), (W_ - .4, H_ - .4), (.4, H_ - .4)]
for l, n in ((p.In1_Cu, 'GND 面 (層2)'), (p.In4_Cu, 'GND 面 (層5)')): zone(l, 'GND', full, 0, n)
sys.path.insert(0, HERE + '/tools/route'); import apply as route; route.draw(b)   # 決めておいた配線を描く
import boardlib as BL
NS = {n.split('/')[-1]: n for n in nets}
for n, q in BL.PLANE3.items(): zone(p.In3_Cu, NS[n], q, 3 if n == 'VDD_DDR' else 2, n + ' 面 (層4)')
for n, q in BL.PLANE2.items(): zone(p.In2_Cu, NS[n], q, 2, n + ' 面 (層3)')
# 表と裏の銅の面: 電源は端子と線のまわりを太らせ、残りは GND で埋める
def poly_zone(l, n, S, pr, name, solid=False, gap=.15):
    for k in range(S.OutlineCount()):
        z = p.ZONE(b); z.SetLayer(l); z.SetNet(nets[n]); o = p.SHAPE_POLY_SET(S.Outline(k)); [o.AddHole(S.Hole(k, h)) for h in range(S.HoleCount(k))]
        z.SetOutline(o); z.thisown = 0; o.thisown = 0; z.SetLocalClearance(mm(gap)); z.SetMinThickness(mm(.15)); z.SetAssignedPriority(pr); z.SetZoneName(name); z.SetPadConnection(p.ZONE_CONNECTION_FULL if solid else p.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(.2)); z.SetThermalReliefSpokeWidth(mm(.25)); z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z)
def rect(x0, y0, x1, y1):
    o = p.SHAPE_POLY_SET(); o.NewOutline(); [o.Append(mm(x + OX), mm(y + OY)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; return o
if os.path.exists(HERE + '/tools/route/board.json') and 'board.json' not in os.environ.get('SKIP', ''):
    sh = lambda n: n.split('/')[-1]; full_net = {sh(n): n for n in nets}
    LOGO = {l: p.SHAPE_POLY_SET() for l in (p.F_Cu, p.B_Cu)}   # 金色のロゴのまわりには銅を流さない
    for d in b.GetDrawings():
        if d.GetLayer() in LOGO:
            if d.GetClass() == 'PCB_TEXT': c = d.GetBoundingBox(); LOGO[d.GetLayer()].Append(rect(*(p.ToMM(v) - 50 + e for v, e in ((c.GetLeft(), -1.2), (c.GetTop(), -.3), (c.GetRight(), 1.2), (c.GetBottom(), .3)))))
            else: d.TransformShapeToPolygon(LOGO[d.GetLayer()], d.GetLayer(), mm(.3), mm(.01), p.ERROR_OUTSIDE)
    for l in (p.F_Cu, p.B_Cu):
        for n, g in BL.FAT.items():
            S = p.SHAPE_POLY_SET()
            for f in b.GetFootprints():
                if f.GetReference() == 'U1': continue
                for q in f.Pads():
                    if sh(q.GetNetname()) == n and q.IsOnLayer(l) and p.ToMM(q.GetPosition().x) - OX < 100 and (f.GetReference(), q.GetNumber()) not in BL.THIN: q.TransformShapeToPolygon(S, l, mm(g), mm(.01), p.ERROR_INSIDE)
            for t_ in b.GetTracks():
                if sh(t_.GetNetname()) == n and t_.IsOnLayer(l) and not (n in BL.THIN_NET and not BL.THIN_NET[n](p.ToMM(t_.GetStart().x) - OX, p.ToMM(t_.GetStart().y) - OY)): t_.TransformShapeToPolygon(S, l, mm(g), mm(.01), p.ERROR_INSIDE)
            S.Simplify(); S.BooleanSubtract(rect(36.3, 23.8, 80.2, 44.8)); S.BooleanSubtract(LOGO[l]); S.BooleanIntersection(rect(.45, .45, 99.55, 79.55))
            if S.OutlineCount(): poly_zone(l, full_net[n], S, 10 + BL.PRI.get(n, 0), n + (' 表' if l == p.F_Cu else ' 裏'), True)
        S = rect(.4, .4, W_ - .4, H_ - .4); S.BooleanSubtract(rect(45.0, 23.6, 80.2, 44.8))
        for t_ in b.GetTracks():
            if sh(t_.GetNetname()).startswith(('USBH_D', 'OTG_D')) and t_.GetClass() != 'PCB_VIA' and t_.IsOnLayer(l): X_ = p.SHAPE_POLY_SET(); t_.TransformShapeToPolygon(X_, l, mm(.3), mm(.01), p.ERROR_INSIDE); S.BooleanSubtract(X_)
        S.BooleanSubtract(LOGO[l]); poly_zone(l, 'GND', S, 0, 'GND ' + ('表' if l == p.F_Cu else '裏'))
ds = b.GetDesignSettings(); ds.m_TrackMinWidth = mm(.09); ds.m_ViasMinSize = mm(.4); ds.m_MinThroughDrill = mm(.2); ds.m_MinClearance = mm(.09); ds.m_ViasMinAnnularWidth = mm(.1); ds.m_CopperEdgeClearance = mm(.3); ds.m_HoleClearance = mm(.19); ds.m_MinResolvedSpokes = 1; ds.SetBoardThickness(mm(1.6))
p.ZONE_FILLER(b).Fill(b.Zones())
for z in b.Zones(): z.SetIsFilled(True)
b.GetTitleBlock().SetTitle('NEMOTO ONE'); b.GetTitleBlock().SetRevision('0.1'); b.GetTitleBlock().SetDate('2026-12-25')
p.SaveBoard(OUT, b)
# 基板の構成(JLCPCB の6層標準品に近い厚み。インピーダンスは発注前に業者の値で再計算する)
t = open(OUT).read(); C6 = [('F.Cu', .035, .0994), ('In1.Cu', .0152, .55), ('In2.Cu', .0152, .1088), ('In3.Cu', .0152, .55), ('In4.Cu', .0152, .0994), ('B.Cu', .035, 0)]
st = '(stackup (layer "F.SilkS" (type "Top Silk Screen") (color "White")) (layer "F.Paste" (type "Top Solder Paste")) (layer "F.Mask" (type "Top Solder Mask") (color "Blue") (thickness 0.015))'
for i, (l, th, d) in enumerate(C6):
    st += f'(layer "{l}" (type "copper") (thickness {th}))'
    if d: st += f'(layer "dielectric {i+1}" (type "{"prepreg" if i % 2 == 0 else "core"}") (thickness {d}) (material "FR4") (epsilon_r {4.1 if i % 2 == 0 else 4.6}) (loss_tangent 0.02))'
st += '(layer "B.Mask" (type "Bottom Solder Mask") (color "Blue") (thickness 0.015)) (layer "B.Paste" (type "Bottom Solder Paste")) (layer "B.SilkS" (type "Bottom Silk Screen") (color "White")) (copper_finish "ENIG") (dielectric_constraints yes))'
assert t.count('(setup') == 1; t = re.sub(r'\(setup\s*(\(stackup.*?\n\t\t\)\s*)?', lambda m: '(setup ' + st + '\n', t, count=1, flags=re.S); open(OUT, 'w').write(t); mark.face(OUT)
print('部品', len(F), '表', sum(v == 'F' for v in placed.values()), '裏', sum(v == 'B' for v in placed.values()))

# 配線の決まり(線幅はこの層構成での概算。発注前に業者のインピーダンス計算で確定する)
import fnmatch
pj = HERE + '/linux-pc.kicad_pro'; J = json.load(open(pj)); base = {'bus_width': 12, 'clearance': .09, 'diff_pair_gap': .15, 'diff_pair_via_gap': .25, 'diff_pair_width': .12, 'line_style': 0, 'microvia_diameter': .3, 'microvia_drill': .1, 'name': 'Default', 'pcb_color': 'rgba(0, 0, 0, 0.000)', 'priority': 2147483647, 'schematic_color': 'rgba(0, 0, 0, 0.000)', 'track_width': .12, 'via_diameter': .45, 'via_drill': .2, 'wire_width': 6}
C = lambda n, pr, **kw: {**base, 'name': n, 'priority': pr, **kw}
J['net_settings'] = {'classes': [base, C('DDR 55ohm', 1, track_width=.13), C('DDR差動 100ohm', 0, track_width=.1, diff_pair_width=.1, diff_pair_gap=.15), C('USB差動 90ohm', 2, track_width=.13, diff_pair_width=.13, diff_pair_gap=.13), C('電源', 4, track_width=.4, via_diameter=.5, via_drill=.25)],
    'meta': {'version': 4}, 'net_colors': None, 'netclass_assignments': None, 'netclass_patterns': [{'netclass': c, 'pattern': q} for c, L in (('DDR差動 100ohm', ['*DDR_DQS*', '*DDR_CK_*']), ('DDR 55ohm', ['*DDR_DQ?', '*DDR_DQ??', '*DDR_DQM*', '*DDR_A*', '*MEM_*', '*DDR_BA*', '*DDR_RASN', '*DDR_CASN', '*DDR_WEN', '*DDR_CSN', '*DDR_CKE', '*DDR_ODT']),
        ('USB差動 90ohm', ['*_DP', '*_DM']), ('電源', ['+5V', '3V3', 'VDD', 'VDDCORE', 'VDD_DDR', 'VBUS_IN', 'VSYS', '*VBUS_CHG', '*VBAT', '*BAT_P', '*BAT_CONN', '*CHG_SW', '*CHG_PMID', '*LX?', '*LX_BST', '*USBH_VBUS', '*SPK_P', '*SPK_N', '*BL_SW', '*BL_A', '*BL_K', '*LCD_VIN', '*LCD_SW', '*LCD_AVDD'])) for q in L]}
json.dump(J, open(pj, 'w'), ensure_ascii=False, indent=2)
