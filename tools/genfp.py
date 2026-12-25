"""STPMIC1 のフットプリント(DS12792 図65 の推奨寸法)と、3D画像用の簡易モデルを作る"""
import os
O = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'lib'))
N = 'STPMIC1_WFQFN-44-1EP_5x6mm_P0.4mm_EP3.6x4.6mm'
f = [f'(footprint "{N}" (version 20241229) (generator "genfp") (layer "F.Cu") (descr "ST WFQFN-44 5x6mm, DS12792 Rev10 Figure 65") (attr smd)',
     '(property "Reference" "REF**" (at 0 -4.3 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))', f'(property "Value" "{N}" (at 0 4.4 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
L = lambda x1, y1, x2, y2, l, w: f.append(f'(fp_line (start {x1} {y1}) (end {x2} {y2}) (stroke (width {w}) (type solid)) (layer "{l}"))')
def rect(x, y, l, w): L(-x, -y, x, -y, l, w); L(x, -y, x, y, l, w); L(x, y, -x, y, l, w); L(-x, y, -x, -y, l, w)
rect(3.1, 3.6, 'F.CrtYd', 0.05); rect(2.5, 3, 'F.Fab', 0.1)
for sx in (-1, 1):
    for sy in (-1, 1):
        if (sx, sy) == (-1, -1): continue
        L(sx * 2.61, sy * 3.11, sx * 2.1, sy * 3.11, 'F.SilkS', .12); L(sx * 2.61, sy * 3.11, sx * 2.61, sy * 2.5, 'F.SilkS', .12)
f.append('(fp_poly (pts (xy -2.6 -2.55) (xy -3.0 -2.75) (xy -3.0 -2.35)) (stroke (width 0.12) (type solid)) (fill yes) (layer "F.SilkS"))')
P = lambda n, x, y, w, h: f.append(f'(pad "{n}" smd roundrect (at {x:.3f} {y:.3f}) (size {w} {h}) (layers "F.Cu" "F.Mask" "F.Paste") (roundrect_rratio 0.25))')
for i in range(12): P(1 + i, -2.45, -2.2 + .4 * i, .8, .22); P(34 - i, 2.45, -2.2 + .4 * i, .8, .22)
for i in range(10): P(13 + i, -1.8 + .4 * i, 2.95, .22, .8); P(44 - i, -1.8 + .4 * i, -2.95, .22, .8)
f.append('(pad "45" smd rect (at 0 0) (size 3.6 4.6) (layers "F.Cu" "F.Mask"))')
for x in (-1.2, 0, 1.2):
    for y in (-1.65, -.55, .55, 1.65):
        f.append(f'(pad "" smd roundrect (at {x} {y}) (size 0.95 0.88) (layers "F.Paste") (roundrect_rratio 0.2))')
for x in (-1.4, -.6, .6, 1.4) if 0 else (-1.3, -.45, .45, 1.3):
    for y in (-1.8, -.9, 0, .9, 1.8): f.append(f'(pad "45" thru_hole circle (at {x} {y}) (size 0.5 0.5) (drill 0.2) (layers "*.Cu") (zone_connect 2))')
f.append(f'(model "${{KIPRJMOD}}/lib/3d/stpmic1.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0))))')
os.makedirs(f'{O}/linuxpc.pretty', exist_ok=True); open(f'{O}/linuxpc.pretty/{N}.kicad_mod', 'w').write('\n'.join(f))

# VRML は 1単位=2.54mm
def box(x, y, z1, z2, sx, sy, col, shin=.2):
    u = 2.54
    return f'Transform {{ translation {x/u:.4f} {y/u:.4f} {(z1+z2)/2/u:.4f} children Shape {{ appearance Appearance {{ material Material {{ diffuseColor {col} specularColor .15 .15 .15 shininess {shin} }} }} geometry Box {{ size {sx/u:.4f} {sy/u:.4f} {(z2-z1)/u:.4f} }} }} }}'
def cyl(x, y, z1, z2, r, col):
    u = 2.54
    return f'Transform {{ translation {x/u:.4f} {y/u:.4f} {(z1+z2)/2/u:.4f} rotation 1 0 0 1.5708 children Shape {{ appearance Appearance {{ material Material {{ diffuseColor {col} specularColor .3 .3 .3 }} }} geometry Cylinder {{ radius {r/u:.4f} height {(z2-z1)/u:.4f} }} }} }}'
F5 = dict(zip('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-', '0E11131519110E 040C040404040E 0E11010204081F 1F02040201110E 02060A121F0202 1F101E0101110E 0608101E11110E 1F010204080808 0E11110E11110E 0E11110F01020C 0E11111F111111 1E11111E11111E 0E11101010110E 1C12111111121C 1F10101E10101F 1F10101E101010 0E11101711110F 1111111F111111 0E04040404040E 0702020202120C 11121418141211 1010101010101F 111B1515111111 11111915131111 0E11111111110E 1E11111E101010 0E11111115120D 1E11111E141211 0F10100E01011E 1F040404040404 1111111111110E 11111111110A04 11111115151B11 11110A040A1111 11110A04040404 1F01020408101F 0000001F000000'.split()))
def text(s, cx, cy, z, h, col='.78 .78 .75'):
    p = h / 7; x0 = cx - (len(s) * 6 - 1) * p / 2; out = []
    for i, c in enumerate(s):
        if c == ' ': continue
        if c == '.': out.append(box(x0 + (i * 6 + 2.5) * p, cy - 3 * p, z, z + .012, p * 1.2, p * 1.2, col)); continue
        for r in range(7):
            bits = int(F5[c][r * 2:r * 2 + 2], 16); run = None
            for q in range(6):
                on = q < 5 and bits >> (4 - q) & 1
                if on and run is None: run = q
                if not on and run is not None:
                    out.append(box(x0 + (i * 6 + (run + q) / 2) * p, cy + (3 - r) * p, z, z + .012, (q - run) * p, p * 1.02, col)); run = None
    return out
BODY = '.10 .10 .11'
def save(name, parts): open(f'{O}/3d/{name}.wrl', 'w').write('#VRML V2.0 utf8\n' + '\n'.join(parts) + '\n')
def bga(name, w, h, top, n, m, ball, dot, lines, skip=lambda i, j: False):
    p = [box(0, 0, .32, top, w, h, BODY), box(0, 0, .32, .55, w + .02, h + .02, '.05 .16 .09')]
    p += [cyl((i - (n - 1) / 2) * .8, (j - (m - 1) / 2) * .8, 0.02, .34, ball / 2, '.75 .75 .78') for i in range(n) for j in range(m) if (i in (0, n - 1) or j in (0, m - 1)) and not skip(i, j)]
    p.append(cyl(-w / 2 + dot, h / 2 - dot, top, top + .012, .45, '.5 .5 .5'))
    for s, y, size in lines: p += text(s, 0, y, top, size)
    save(name, p)
os.makedirs(f'{O}/3d', exist_ok=True)
bga('lfbga448', 18, 18, 1.4, 22, 22, .4, 1.4, [('STM32MP157', 3.2, 1.9), ('DAA1', 0, 1.9), ('CORTEX-A7 X2', -3.6, 1.1)])
bga('fbga96', 8, 14, 1.1, 9, 16, .45, 1, [('D9WFJ' if 0 else 'DDR3L', 2.2, 1.3), ('4GB X16' if 0 else '512MB', -.4, 1.3)], lambda i, j: 3 <= i <= 5)
p = [box(0, 0, .02, .75, 5, 6, BODY), cyl(-1.9, 2.4, .75, .762, .25, '.5 .5 .5')] + text('STPMIC1A', 0, 0, .75, .62)
for i in range(12): p += [box(s * 2.32, 2.2 - .4 * i, 0, .2, .4, .21, '.8 .8 .82') for s in (-1, 1)]
for i in range(10): p += [box(-1.8 + .4 * i, s * 2.82, 0, .2, .21, .4, '.8 .8 .82') for s in (-1, 1)]
save('stpmic1', p)
# 小型水晶の外形モデル
save('xtal2016', [box(0, 0, .02, .3, 2, 1.6, '.35 .3 .25'), box(0, 0, .3, .5, 1.8, 1.4, '.8 .8 .82', .6)] + text('24', 0, 0, .5, .5, '.3 .3 .3'))

# ───── 無線・USB-C電源・スピーカー ─────
class FP:
    def __init__(s, name, descr, attr='smd', ry=0): s.n, s.f = name, [f'(footprint "{name}" (version 20241229) (generator "genfp") (layer "F.Cu") (descr "{descr}") (attr {attr})', f'(property "Reference" "REF**" (at 0 {-ry} 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))', f'(property "Value" "{name}" (at 0 {ry} 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
    def pad(s, n, x, y, w, h, extra='', layers='"F.Cu" "F.Mask" "F.Paste"', shape='rect'): s.f.append(f'(pad "{n}" smd {shape} (at {x:.3f} {y:.3f}) (size {w} {h}) (layers {layers}) {extra})')
    def line(s, x1, y1, x2, y2, l='F.SilkS', w=.12): s.f.append(f'(fp_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (stroke (width {w}) (type solid)) (layer "{l}"))')
    def rect(s, x1, y1, x2, y2, l, w=.05): s.f.append(f'(fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width {w}) (type solid)) (fill no) (layer "{l}"))')
    def mark(s, x, y): s.f.append(f'(fp_poly (pts (xy {x} {y}) (xy {x-.4:.3f} {y-.2:.3f}) (xy {x-.4:.3f} {y+.2:.3f})) (stroke (width 0.12) (type solid)) (fill yes) (layer "F.SilkS"))')
    def keep(s, pts, name): s.f.append(f'(zone (net 0) (net_name "") (layers "*.Cu") (name "{name}") (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.25) (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed)) (fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) (polygon (pts {" ".join(f"(xy {x:.3f} {y:.3f})" for x, y in pts)})))')
    def done(s, model): s.f.append(f'(model "${{KIPRJMOD}}/lib/3d/{model}.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0))))'); open(f'{O}/linuxpc.pretty/{s.n}.kicad_mod', 'w').write('\n'.join(s.f))
import math
# Sterling-LWB+ 453-00085: 資料 v2.3 の推奨パターン(上から見た図)。原点はモジュールの中心、上の端 = 基板の端
w = FP('Sterling-LWBplus_453-00085', 'Ezurio Sterling-LWB+ 453-00085, chip antenna, 15.5x21mm, recommended footprint of datasheet v2.3; top edge = host board edge', ry=12)
X = lambda v: v - 7.75
Y = lambda v: 10.5 - v      # 図の下の端からの距離
for i in range(14): w.pad(1 + i, X(.75), Y(1.78 + 13 - i), .76, .76); w.pad(41 - i, X(14.75), Y(1.78 + 13 - i), .76, .76)
for i in range(13): w.pad(15 + i, X(1.75 + i), Y(.78), .76, .76)
for i, (x, y) in enumerate(((5.76, 9.78), (5.76, 8.28), (5.76, 6.78), (9.76, 6.78), (9.76, 8.28), (9.76, 9.78))): w.pad(42 + i, X(x), Y(y), .76, .76)
w.rect(-7.75, -10.5, 7.75, 10.5, 'F.Fab', .1); w.rect(-8, -10.75, 8, 10.75, 'F.CrtYd')
for sx in (-1, 1): w.line(sx * 7.87, -10, sx * 7.87, 10.62); 
w.line(-7.87, 10.62, 7.87, 10.62); w.mark(-8.1, Y(14.78))
w.keep([(X(5.66), -10.5), (X(13.68), -10.5), (X(13.68), -10.5 + 6.55), (X(5.66), -10.5 + 6.55)], 'アンテナ(資料の指定)')
w.keep([(X(-4), -10.5), (X(19.5), -10.5), (X(19.5), -10.5 + 5.4), (X(-4), -10.5 + 5.4)], 'アンテナ(余裕)')
w.keep([(X(2.03) + 1.1 * math.cos(a * math.pi / 8), -10.5 + 4.7 + 1.1 * math.sin(a * math.pi / 8)) for a in range(16)], '検査端子(資料の指定)')
w.done('lwbplus')
# 3D: 高さ 2.3mm(基板 0.8、金属のふた 1.4 まで)
G = '.07 .30 .14'; SI = '.74 .75 .78'
q = [box(0, 0, .02, .8, 15.5, 21, G), box(.2, -2.6, .8, 1.0, 12, 12, '.05 .2 .1'), box(.2, -2.6, 1.0, 2.3, 11.3, 11.3, SI, .5), box(1.9, 9.05, .8, 2.1, 3.2, 1.6, '.93 .93 .9'), box(.45, 9.05, .8, 2.12, .35, 1.62, '.8 .8 .82'), box(3.35, 9.05, .8, 2.12, .35, 1.62, '.8 .8 .82'), box(3.6, 6.1, .8, .812, 7.6, 1.6, '.92 .92 .92')]
q += text('WI-FI BT', .2, -.6, 2.3, 1.15, '.25 .26 .28') + text('LWB PLUS', .2, -3.1, 2.3, 1.15, '.25 .26 .28') + text('201-210737', .2, -5.4, 2.3, .8, '.25 .26 .28') + text('453-00085', 3.6, 6.1, .812, .85, '.05 .05 .05')
q += [box(x, y, .8, 1.25, .5, .9, '.55 .45 .35') for x, y in ((-6.8, -6.2), (-6, 6.1), (-5.2, 6.6), (-3.8, 8.4))] + [box(4.2, -9.6, .8, 1.6, 1.8, 1, '.55 .45 .35')]
save('lwbplus', q)
# TPS25810: RVC0020A の推奨パターン
r = FP('TPS25810_RVC0020A_WQFN-20-1EP_3x4mm_P0.5mm', 'TI RVC0020A WQFN-20 3x4mm P0.5mm, SLVSCR1C', ry=3.2)
for i in range(6): r.pad(1 + i, -1.4, -1.25 + .5 * i, .6, .2); r.pad(16 - i, 1.4, -1.25 + .5 * i, .6, .2)
for i in range(4): r.pad(7 + i, -.75 + .5 * i, 1.9, .2, .6); r.pad(20 - i, -.75 + .5 * i, -1.9, .2, .6)
r.pad(21, 0, 0, 1.6, 2.6, layers='"F.Cu" "F.Mask"')
for x in (-.4, .4):
    for y in (-.65, .65): r.pad('', x, y, .68, 1.08, layers='"F.Paste"')
for x in (-.5, .5):
    for y in (-1, 0, 1): r.f.append(f'(pad "21" thru_hole circle (at {x} {y}) (size 0.5 0.5) (drill 0.2) (layers "*.Cu") (zone_connect 2))')
r.rect(-1.95, -2.45, 1.95, 2.45, 'F.CrtYd'); r.rect(-1.5, -2, 1.5, 2, 'F.Fab', .1); r.mark(-1.85, -1.6)
for sx, sy in ((1, -1), (1, 1), (-1, 1)): r.line(sx * 1.61, sy * 2.11, sx * 1.1, sy * 2.11); r.line(sx * 1.61, sy * 2.11, sx * 1.61, sy * 1.55)
r.done('tps25810'); save('tps25810', [box(0, 0, .02, .75, 3, 4, BODY), cyl(-1.05, 1.5, .75, .762, .2, '.5 .5 .5')] + text('25810', 0, 0, .75, .5) + [box(sx * 1.38, 1.25 - .5 * i, 0, .2, .3, .2, '.8 .8 .82') for sx in (-1, 1) for i in range(6)])
# スピーカー AS02508MS: 両面テープで貼り、右端の2つの端子から短い線で基板のパッドへ。長さ方向が左右
k_ = FP('SPK_AS02508MS', 'PUI Audio AS02508MS 25x9x3mm speaker, glued, two short wires to pads', ry=6)
k_.pad(1, 14.6, -1.6, 2, 1.8); k_.pad(2, 14.6, 1.6, 2, 1.8)
k_.rect(-12.9, -4.9, 16, 4.9, 'F.CrtYd'); k_.rect(-12.5, -4.5, 12.5, 4.5, 'F.Fab', .1)
for x1, y1, x2, y2 in ((-12.65, -4.65, 12.65, -4.65), (-12.65, 4.65, 12.65, 4.65), (-12.65, -4.65, -12.65, 4.65)): k_.line(x1, y1, x2, y2)
k_.line(15.1, -3.4, 14.1, -3.4, w=.15); k_.line(14.6, -3.9, 14.6, -2.9, w=.15)
k_.done('speaker')
D = '.09 .09 .10'; q = [box(0, 0, 0, 2.6, 25, 9, D), box(0, 0, 2.6, 2.75, 21.5, 6.6, '.16 .16 .17')]
def oval(z1, z2, L, H, c): return [box(0, 0, z1, z2, L - H, H, c, .5), cyl(-(L - H) / 2, 0, z1, z2, H / 2, c), cyl((L - H) / 2, 0, z1, z2, H / 2, c)]
q += oval(2.7, 2.98, 21, 6.3, '.05 .05 .05') + oval(2.98, 3.0, 17.6, 4.0, '.62 .60 .55')
q += [box(12.2, sy * 1.1, .1, .3, 1.4, 1.2, '.85 .7 .3') for sy in (-1, 1)] + [box(13.4, sy * 1.35, .1, .5, 2.4, .6, c) for sy, c in ((1, '.75 .08 .06'), (-1, '.05 .05 .05'))] + [box(14.6, sy * 1.6, 0, .35, 1.3, 1.1, '.8 .8 .82', .6) for sy in (-1, 1)]
save('speaker', q)

# BQ27441 残量計: DRZ0012A の推奨パターン(資料 26 ページ)
g_ = FP('BQ27441_DRZ0012A_VSON-12-1EP_2.5x4mm_P0.4mm', 'TI DRZ0012A VSON-12 4x2.5mm P0.4mm, SLUSBH1C page 26', ry=2.6)
for i in range(6): g_.pad(1 + i, -1.9, -1 + .4 * i, .6, .2); g_.pad(12 - i, 1.9, -1 + .4 * i, .6, .2)
g_.pad(13, 0, 0, 2.45, 1.95, layers='"F.Cu" "F.Mask"')
for x in (-1.125, 1.125): g_.pad(13, x, 0, .2, 2.9, layers='"F.Cu" "F.Mask"')
for x in (-.6, .6):
    for y in (-.48, .48): g_.pad('', x, y, 1.0, .76, layers='"F.Paste"')
for x, y in ((0, 0), (0, -.725), (0, .725), (-.975, 0), (.975, 0)): g_.f.append(f'(pad "13" thru_hole circle (at {x} {y}) (size 0.45 0.45) (drill 0.2) (layers "*.Cu") (zone_connect 2))')
g_.rect(-2.45, -1.7, 2.45, 1.7, 'F.CrtYd'); g_.rect(-2, -1.25, 2, 1.25, 'F.Fab', .1); g_.mark(-2.45, -1)
for sy in (-1, 1): g_.line(-1.0, sy * 1.6, 1.0, sy * 1.6) if 0 else g_.line(1.5, sy * 1.42, 2.1, sy * 1.42)
g_.done('bq27441'); save('bq27441', [box(0, 0, .02, .9, 4, 2.5, BODY), cyl(-1.6, .85, .9, .912, .16, '.5 .5 .5')] + text('BQ27441', .1, 0, .9, .45) + [box(sx * 1.88, 1 - .4 * i, 0, .2, .3, .2, '.8 .8 .82') for sx in (-1, 1) for i in range(6)])
save('tusb320', [box(0, 0, .02, .4, 1.6, 1.6, BODY), cyl(-.5, .5, .4, .412, .12, '.5 .5 .5')] + text('320', 0, -.1, .4, .4) + [box(sx * .72, (.6 - .4 * i), 0, .15, .18, .2, '.8 .8 .82') for sx in (-1, 1) for i in range(4)])
# 電池の端子 Pico-Lock 504050-0391(高さ 2mm、下側から差す)
IV = '.93 .92 .88'
q = [box(0, -.3, .05, 2.0, 8.2, 5.2, IV), box(0, -2.2, .3, 1.75, 4.6, 1.6, '.30 .30 .32'), box(-3.9, -2.4, 0, .8, 1.0, 1.4, SI, .5), box(3.9, -2.4, 0, .8, 1.0, 1.4, SI, .5)] + [box(x, 2.8, 0, .3, .5, .9, '.85 .75 .45') for x in (-1.5, 0, 1.5)]
save('picolock3', q)

# ───── 電池(基板の横、画面の裏に貼る)。原点は電池の中心、高さは基板の表面から ─────
BN, BW, BH, BT = 'BAT_LiPo_1S_60x90', 60, 90, 6.5
f = [f'(footprint "{BN}" (version 20241229) (generator "genfp") (layer "F.Cu") (descr "Space for a 1-cell LiPo pack up to {BW}x{BH}x{BT} mm, beside the board, behind the display") (attr exclude_from_pos_files)',
     '(property "Reference" "REF**" (at 0 -20 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))', f'(property "Value" "{BN}" (at 0 20 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
     f'(fp_rect (start {-BW/2} {-BH/2}) (end {BW/2} {BH/2}) (stroke (width 0.1) (type solid)) (fill no) (layer "Dwgs.User"))', '(model "${KIPRJMOD}/lib/3d/battery.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0))))']
open(f'{O}/linuxpc.pretty/{BN}.kicad_mod', 'w').write('\n'.join(f))
GAP = 3.0; ZB = -1.6 - GAP + .1
save('battery', [box(0, 0, ZB, ZB + BT, BW, BH - 5, '.62 .64 .67', .5), box(0, BH / 2 - 2.5, ZB + .6, ZB + BT - 1.2, BW - 3, 5, '.80 .62 .15'), box(0, 0, ZB + BT, ZB + BT + .02, 40, 30, '.93 .93 .92')] + text('LI-PO 1S', 0, 8, ZB + BT + .02, 4, '.12 .13 .16') + text('3.7V 4000MAH', 0, 0, ZB + BT + .02, 3, '.12 .13 .16') + text('SAMPLE', 0, -8, ZB + BT + .02, 3, '.70 .10 .08'))

# ───── 7インチ タッチ画面 ER-TFT070A2-6 + ER-TPC070-6(1024×600、資料 3.3 の外形)。原点は外形の中心、見る人から見た向き ─────
import struct, subprocess, tempfile
PN = 'LCD_ER-TFT070A2-6_CTP'; PW, PH, TH = 164.9, 100.0, 5.1; AW, AH, AL, AT = 154.2144, 85.92, 3.57, 4.75   # AL, AT = 左と上の縁から表示部まで
f = [f'(footprint "{PN}" (version 20241229) (generator "genfp") (layer "F.Cu") (descr "EastRising ER-TFT070A2-6 7in 1024x600 with capacitive touch ER-TPC070-6, fixed {GAP} mm above the board") (attr exclude_from_pos_files)',
     '(property "Reference" "REF**" (at 0 -35 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))', f'(property "Value" "{PN}" (at 0 35 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
def frect(x1, y1, x2, y2, l): f.append(f'(fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.1) (type solid)) (fill no) (layer "{l}"))')
frect(-PW / 2, -PH / 2, PW / 2, PH / 2, 'Dwgs.User'); ax, ay = -PW / 2 + AL, -PH / 2 + AT; frect(ax, ay, ax + AW, ay + AH, 'Dwgs.User')
f.append('(model "${KIPRJMOD}/lib/3d/lcd70.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0))))')
open(f'{O}/linuxpc.pretty/{PN}.kicad_mod', 'w').write('\n'.join(f))
Z0, Z1 = GAP, GAP + TH
q = [box(0, 0, Z0, Z0 + 3.4, PW, PH, '.55 .56 .58', .4), box(0, 0, Z0 + 3.4, Z1, PW - .4, PH - .4, '.015 .015 .02', .9)]
def screen():
    """tools/screen.js が描いた 1024×600 の見本を、1画素=0.1506×0.1432mm の実寸の面にする(同じ色の続きは1枚にまとめる)"""
    bmp = tempfile.mktemp('.bmp'); subprocess.run(['osascript', '-l', 'JavaScript', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'screen.js'), bmp], check=True, capture_output=True)
    d = open(bmp, 'rb').read(); os.remove(bmp); off, = struct.unpack('<I', d[10:14]); w, h = struct.unpack('<ii', d[18:26]); bpp, = struct.unpack('<H', d[28:30]); assert (w, abs(h)) == (1024, 600), (w, h)
    B = bpp // 8; row = (w * B + 3) // 4 * 4; H = abs(h); Q = lambda v: min(255, (v + 12) // 24 * 24); live, rects = {}, []
    if bpp == 32: r_, g_, b_ = (([0xff, 0xff00, 0xff0000, 0xff000000].index(m)) for m in struct.unpack('<III', d[54:66]))
    else: b_, g_, r_ = 0, 1, 2
    for y in range(H):
        o = off + (y if h < 0 else H - 1 - y) * row; runs, x0, last = {}, 0, None
        for x in range(w + 1):
            c = (Q(d[o + x * B + r_]), Q(d[o + x * B + g_]), Q(d[o + x * B + b_])) if x < w else None
            if c != last:
                if last is not None: runs[(x0, x, last)] = y
                x0, last = x, c
        nxt = {}
        for k_ in runs: nxt[k_] = live.pop(k_, y)
        rects += [(k_[0], y0, k_[1], y, k_[2]) for k_, y0 in live.items()]; live = nxt
    rects += [(k_[0], y0, k_[1], H, k_[2]) for k_, y0 in live.items()]
    by = {}
    for x1, y1, x2, y2, c in rects: by.setdefault(c, []).append((x1, y1, x2, y2))
    U = 2.54; px, py = AW / w, AH / H; X = lambda v: f'{(-PW / 2 + AL + v * px) / U:.5f}'; Y = lambda v: f'{(PH / 2 - AT - v * py) / U:.5f}'; z = f'{(Z1 + .02) / U:.5f}'; out = []
    for c, L in by.items():
        col = ' '.join(f'{(v / 255) ** 1.6:.3f}' for v in c); pts, idx = [], []
        for i, (x1, y1, x2, y2) in enumerate(L):
            pts += [f'{X(a)} {Y(b)} {z}' for a, b in ((x1, y2), (x2, y2), (x2, y1), (x1, y1))]; idx.append(f'{4*i},{4*i+1},{4*i+2},{4*i+3},-1')
        out.append(f'Shape {{ appearance Appearance {{ material Material {{ diffuseColor {col} emissiveColor {col} specularColor 0 0 0 }} }} geometry IndexedFaceSet {{ solid FALSE coord Coordinate {{ point [{", ".join(pts)}] }} coordIndex [{",".join(idx)}] }} }}')
    print('画面の見本', len(rects), '面', len(by), '色'); return out
q += screen()
# ケーブル: 下の端で折り返して、基板との間を端子まで戻る。yt = 端子の中(画面の中心から上へ何mmか)
C_ = '.72 .38 .08'
def tail(xc, w, yt, zf, drop=2.4): return [box(xc, -PH / 2 - drop, 1.1, zf, w, .12, C_), box(xc, -PH / 2 - drop / 2, zf - .06, zf + .06, w, drop, C_), box(xc, (-PH / 2 - drop + yt) / 2, 1.0, 1.12, w, PH / 2 + drop + yt, C_)]
JY, TY = 107 - 70.0, 107 - 47.5   # place.py の J901 と J902 の位置(画面の下の端は基板の座標で y=107)
q += tail(-PW / 2 + 81.95, 25.5, -PH / 2 + JY, Z0 + 2.6) + tail(-PW / 2 + 153.5, 5.5, -PH / 2 + TY, Z1 - .5, 3.2)
tx = PW / 2 - 3.36 - 7.5; q += [box(tx, -PH / 2 + 11.5, 1.0, 1.14, 15, 13, C_), box(tx, -PH / 2 + 11.5, 1.14, 2.0, 5, 5, BODY)]
save('lcd70', q)
