"""基板全体の配線を、銅の層ごとに色分けした図(SVG)にする。引数: 基板 出力.svg"""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew as p; from boardlib import POWER
b = p.LoadBoard(sys.argv[1]); sh = lambda n: n.split('/')[-1]; mx = lambda v: p.ToMM(v) - 50; S = 13; PW, PH = 100 * S, 80 * S; o = []
PC = {'GND': '#3d4d49', 'VDDCORE': '#ff5a5a', 'VDD_DDR': '#4fc36b', 'VDD': '#4f9dff', '3V3': '#ffa13d', 'VSYS': '#b46bff', '+5V': '#d98a5a'}
def col(n):
    n = sh(n)
    if n in PC: return PC[n]
    if n.startswith(('USBH_D', 'OTG_D', 'CON_D')): return '#ffffff'
    if n in POWER: return '#e0c04a'
    if n.startswith(('DDR_', 'MEM_', 'VREF')): return '#2f8f86'
    if re.match(r'(LCD|TFT)_([RGB]\d|CLK|DE|HS|VS)', n): return '#ff7fb5'
    if n.startswith(('SD', 'WL_', 'BT_')): return '#63d5ff'
    return '#9fe08a'
T = [(p.F_Cu, '1層目(表)'), (p.In2_Cu, '3層目(内側・信号と電源)'), (p.In3_Cu, '4層目(内側・電源の面)'), (p.B_Cu, '6層目(裏。表から透かして見た向き)')]; GAP, TOP = 44, 130; WW = PW * 2 + GAP * 3; HH = TOP + 2 * (PH + 70) + 110
o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{WW}" height="{HH}" viewBox="0 0 {WW} {HH}" font-family="Hiragino Sans"><rect width="100%" height="100%" fill="#0d1715"/><text x="{GAP}" y="60" font-size="40" fill="#f1ead9" font-weight="600">NEMOTO ONE  基板全体の配線</text>')
def path(P, X, Y):
    d = ''
    for k in range(P.OutlineCount()):
        for c in [P.Outline(k)] + [P.Hole(k, h) for h in range(P.HoleCount(k))]: d += 'M' + 'L'.join(f'{X(mx(c.CPoint(i).x)):.1f} {Y(mx(c.CPoint(i).y)):.1f}' for i in range(c.PointCount())) + 'Z'
    return d
for i, (l, name) in enumerate(T):
    ox = GAP + i % 2 * (PW + GAP); oy = TOP + i // 2 * (PH + 70); X = lambda x: ox + x * S; Y = lambda y: oy + y * S
    o.append(f'<text x="{ox}" y="{oy - 14}" font-size="26" fill="#c9c2b0">{name}</text><clipPath id="c{i}"><rect x="{ox}" y="{oy}" width="{PW}" height="{PH}" rx="{3 * S}"/></clipPath><g clip-path="url(#c{i})"><rect x="{ox}" y="{oy}" width="{PW}" height="{PH}" fill="#13231f"/>')
    for z in sorted((z for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(l)), key=lambda z: z.GetAssignedPriority()): g = sh(z.GetNetname()) == 'GND'; o.append(f'<path d="{path(z.GetFilledPolysList(l), X, Y)}" fill="{"#1d302b" if g else col(z.GetNetname())}" opacity="{1 if g else .55 if l in (p.F_Cu, p.B_Cu) else .5}" fill-rule="evenodd"/>')
    for f in b.GetFootprints():
        if f.GetReference() in ('LCD1', 'BT1'): continue
        for q in f.Pads():
            if q.IsOnLayer(l) and l != p.In3_Cu: P = p.SHAPE_POLY_SET(); q.TransformShapeToPolygon(P, l, 0, p.FromMM(.02), p.ERROR_INSIDE); o.append(f'<path d="{path(P, X, Y)}" fill="{col(q.GetNetname()) if q.GetNetname() else "#33443f"}" opacity=".75"/>')
    for t in sorted(b.GetTracks(), key=lambda t: t.GetClass() == 'PCB_VIA'):
        a = t.GetStart()
        if t.GetClass() == 'PCB_VIA': o.append(f'<circle cx="{X(mx(a.x)):.1f}" cy="{Y(mx(a.y)):.1f}" r="{.2 * S:.1f}" fill="{col(t.GetNetname())}" opacity=".9"/><circle cx="{X(mx(a.x)):.1f}" cy="{Y(mx(a.y)):.1f}" r="{.09 * S:.1f}" fill="#0d1715"/>')
        elif t.GetLayer() == l: e = t.GetEnd(); o.append(f'<line x1="{X(mx(a.x)):.1f}" y1="{Y(mx(a.y)):.1f}" x2="{X(mx(e.x)):.1f}" y2="{Y(mx(e.y)):.1f}" stroke="{col(t.GetNetname())}" stroke-width="{max(p.ToMM(t.GetWidth()) * S, 1.4):.1f}" stroke-linecap="round"/>')
    o.append('</g>')
x, y = GAP, HH - 62
for c, s in (('#ff5a5a', 'CPUの芯 1.2V'), ('#4f9dff', '入出力 3.3V'), ('#ffa13d', '周辺 3.3V'), ('#4fc36b', 'メモリ 1.35V'), ('#b46bff', '電池・充電から'), ('#d98a5a', '5V'), ('#e0c04a', 'そのほかの電源'), ('#ff7fb5', '画面'), ('#63d5ff', 'SD・無線'), ('#ffffff', 'USB'), ('#2f8f86', 'メモリ信号'), ('#9fe08a', 'そのほかの信号'), ('#3d4d49', 'GND')): o.append(f'<rect x="{x}" y="{y}" width="34" height="13" rx="6" fill="{c}"/><text x="{x + 44}" y="{y + 15}" font-size="21" fill="#c9c2b0">{s}</text>'); x += 44 + sum(21 if ord(k) > 255 else 12 for k in s) + 34
o.append('</svg>'); open(sys.argv[2], 'w').write('\n'.join(o))
