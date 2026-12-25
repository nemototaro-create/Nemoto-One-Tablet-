"""CPU とメモリの間の配線を、層ごとに色分けした図(SVG)にする。引数: 基板 出力.svg"""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ddrlib import *
b = p.LoadBoard(sys.argv[1]); X0, Y0, X1, Y1 = 46.5, 21.5, 81, 46.5; S = 30; PW, PH = (X1 - X0) * S, (Y1 - Y0) * S; o = []
def col(n):
    n = n.replace('MEM_', 'DDR_')
    if 'CK_' in n or n.endswith(('CK_P', 'CK_N')): return '#ffffff'
    m = re.search(r'DDR_(DQM|DQS|DQ)(\d+)', n)
    if m: k = int(m[2]); return ('#ff8a3d' if (k < 8 if m[1] == 'DQ' else k == 0) else '#3fc7ff')
    if n in ('VDD_DDR', 'VREF_DDR'): return '#7a6a58' if n == 'VDD_DDR' else '#d873ff'
    if n == 'GND' or not n: return '#4a5a55'
    return '#7be08a'
T = [(p.F_Cu, '1層目(表)'), (p.In2_Cu, '3層目(内側)'), (p.B_Cu, '6層目(裏)')]; GAP = 40; TOP = 150; WW = PW * 3 + GAP * 4; HH = PH + TOP + 150
o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{WW:.0f}" height="{HH:.0f}" viewBox="0 0 {WW:.0f} {HH:.0f}" font-family="Hiragino Sans"><rect width="100%" height="100%" fill="#0d1715"/>')
o.append(f'<text x="{GAP}" y="62" font-size="42" fill="#f1ead9" font-weight="600">NEMOTO ONE  CPU とメモリの間の配線</text>')
for i, (l, name) in enumerate(T):
    ox = GAP + i * (PW + GAP); X = lambda x: ox + (x - X0) * S; Y = lambda y: TOP + (y - Y0) * S
    o.append(f'<text x="{ox}" y="{TOP - 18}" font-size="30" fill="#c9c2b0">{name}</text><clipPath id="c{i}"><rect x="{ox}" y="{TOP}" width="{PW}" height="{PH}" rx="8"/></clipPath><g clip-path="url(#c{i})"><rect x="{ox}" y="{TOP}" width="{PW}" height="{PH}" fill="#13231f"/>')
    for f in b.GetFootprints():
        if f.GetReference() in ('LCD1', 'BT1'): continue
        for q in f.Pads():
            if not q.IsOnLayer(l): continue
            x, y, w, h = mmx(q.GetPosition().x), mmx(q.GetPosition().y), p.ToMM(q.GetSize().x), p.ToMM(q.GetSize().y)
            if X0 - 2 < x < X1 + 2 and Y0 - 2 < y < Y1 + 2: o.append(f'<rect x="{-w/2*S:.1f}" y="{-h/2*S:.1f}" width="{w*S:.1f}" height="{h*S:.1f}" rx="{(min(w,h)/2 if abs(w-h)<.01 else .05)*S:.1f}" fill="{col(short(q.GetNetname()))}" opacity=".45" transform="translate({X(x):.1f},{Y(y):.1f}) rotate({-q.GetOrientationDegrees():.0f})"/>')
    for t in b.GetTracks():
        a = t.GetStart(); n = short(t.GetNetname())
        if t.GetClass() == 'PCB_VIA': o.append(f'<circle cx="{X(mmx(a.x)):.1f}" cy="{Y(mmx(a.y)):.1f}" r="{.17*S:.1f}" fill="{col(n)}" opacity=".8"/><circle cx="{X(mmx(a.x)):.1f}" cy="{Y(mmx(a.y)):.1f}" r="{.08*S:.1f}" fill="#0d1715"/>')
        elif t.GetLayer() == l: e = t.GetEnd(); o.append(f'<line x1="{X(mmx(a.x)):.1f}" y1="{Y(mmx(a.y)):.1f}" x2="{X(mmx(e.x)):.1f}" y2="{Y(mmx(e.y)):.1f}" stroke="{col(n)}" stroke-width="{p.ToMM(t.GetWidth())*S:.1f}" stroke-linecap="round"/>')
    o.append('</g>')
x = GAP
for c, s in (('#ff8a3d', 'データ 前半8本'), ('#3fc7ff', 'データ 後半8本'), ('#7be08a', 'アドレスと制御 24本'), ('#ffffff', 'クロック'), ('#d873ff', '基準電圧'), ('#7a6a58', 'メモリの電源'), ('#4a5a55', 'GND・その他')):
    o.append(f'<rect x="{x}" y="{TOP+PH+52}" width="44" height="14" rx="7" fill="{c}"/><text x="{x+58}" y="{TOP+PH+70}" font-size="28" fill="#c9c2b0">{s}</text>'); x += 58 + 30 * len(s) + 40
o.append(f'<text x="{GAP}" y="{TOP+PH+122}" font-size="26" fill="#8f9a92">左がCPU、右がメモリ。折り返しは、線の長さをそろえるためのもの。</text></svg>'); open(sys.argv[2], 'w').write('\n'.join(o))
