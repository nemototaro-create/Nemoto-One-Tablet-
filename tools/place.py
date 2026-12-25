"""接続一覧(netlist)から基板を作り、部品を配置する。KiCad 付属の Python で動かす。
使い方: python3 place.py 接続一覧 出力.kicad_pcb"""
import sys, os, re, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew as p, kigen as k
from collections import defaultdict
HERE = os.path.abspath(os.path.dirname(__file__) + '/..'); S = '/Applications/KiCad/KiCad.app/Contents/SharedSupport'
W_, H_, OX, OY = 100.0, 80.0, 50.0, 50.0
mm = p.FromMM; V = lambda x, y: p.VECTOR2I(mm(x + OX), mm(y + OY))
net = k.parse(open(sys.argv[1]).read()); sec = lambda n: next(x for x in net if isinstance(x, list) and x[0] == n)
g = lambda c, key: next((str(x[1]) for x in c if isinstance(x, list) and x[0] == key), '')
short = lambda n: n.split('/')[-1]

b = p.BOARD(); b.SetCopperLayerCount(6)
for i, n in ((p.F_Cu, 'F.Cu'), (p.In1_Cu, 'GND1'), (p.In2_Cu, 'SIG2'), (p.In3_Cu, 'PWR'), (p.In4_Cu, 'GND2'), (p.B_Cu, 'B.Cu')): b.SetLayerName(i, n)
for i in (p.In1_Cu, p.In3_Cu, p.In4_Cu): b.SetLayerType(i, p.LT_POWER)
nets, F, val, PN = {}, {}, {}, defaultdict(dict)
for n in sec('nets')[1:]:
    ni = p.NETINFO_ITEM(b, g(n, 'name')); b.Add(ni); nets[g(n, 'name')] = ni
    for x in n:
        if isinstance(x, list) and x[0] == 'node': PN[g(x, 'ref')][g(x, 'pin')] = g(n, 'name')
M3 = {'U1': 'lfbga448', 'U301': 'fbga96', 'Y401': 'xtal2016', 'U1002': 'tusb320', 'J1001': 'picolock3'}
ALT = {'U601': 'Package_DFN_QFN.3dshapes/TQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm', 'U1102': 'Package_DFN_QFN.3dshapes/Texas_RGE0024H_VQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm'}
for c in sec('components')[1:]:
    r = g(c, 'ref'); lib, fn = g(c, 'footprint').split(':')
    f = p.FootprintLoad(f'{HERE}/lib/linuxpc.pretty' if lib == 'linuxpc' else f'{S}/footprints/{lib}.pretty', fn); assert f, (r, lib, fn)
    f.SetReference(r); f.SetValue(g(c, 'value')); f.SetFPID(p.LIB_ID(lib, fn)); b.Add(f); F[r] = f; val[r] = g(c, 'value')
    path = next((x for x in c if isinstance(x, list) and x[0] == 'sheetpath'), None)
    ts = next((str(x[1]) for x in c if isinstance(x, list) and x[0] == 'tstamps'), '')
    f.SetPath(p.KIID_PATH((g(path, 'tstamps') if path else '/') + ts))
    for pad in f.Pads():
        if pad.GetNumber() in PN[r]: pad.SetNet(nets[PN[r][pad.GetNumber()]])
    if any(isinstance(x, list) and x[0] == 'property' and g(x, 'name') == 'dnp' for x in c): f.SetDNP(True); f.Models().clear()   # 穴や接点だけ残して部品は付けない
    m = f'${{KIPRJMOD}}/lib/3d/{M3[r]}.wrl' if r in M3 else '${KICAD9_3DMODEL_DIR}/' + ALT[r] + '.step' if r in ALT else None
    if m:
        if r in ALT: assert os.path.exists(f'{S}/3dmodels/{ALT[r]}.step'), r
        f.Models().clear(); q = p.FP_3DMODEL(); q.m_Filename = m; f.Models().push_back(q)

# ───── 場所の管理(部品の占有範囲)。面ごとに矩形を持つ ─────
class Occ:
    """5mm 区画ごとに記録し、近くの部品だけを調べる"""
    def __init__(s): s.c = defaultdict(list)
    def cells(s, q, e=0.): return ((i, j) for i in range(int((q[0] - e) // 5), int((q[2] + e) // 5) + 1) for j in range(int((q[1] - e) // 5), int((q[3] + e) // 5) + 1))
    def append(s, q):
        for c in s.cells(q): s.c[c].append(q)
    def hit(s, q, gap):
        a, b_, c, d = q[0] - gap, q[1] - gap, q[2] + gap, q[3] + gap
        return any(a < o[2] and c > o[0] and b_ < o[3] and d > o[1] for i in s.cells(q, gap) for o in s.c.get(i, ()))
occ = {'F': Occ(), 'B': Occ()}; placed = {}
def cy(f):
    c = f.GetCourtyard(p.B_CrtYd if f.IsFlipped() else p.F_CrtYd); bb = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
    return [p.ToMM(v) - o for v, o in ((bb.GetLeft(), OX), (bb.GetTop(), OY), (bb.GetRight(), OX), (bb.GetBottom(), OY))]
def put(r, x, y, a=0, side='F', reg=True):
    f = F[r]
    if side == 'B' and not f.IsFlipped(): f.Flip(f.GetPosition(), p.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(a); f.SetPosition(V(x, y))
    if r in ('LCD1', 'BT1'): placed[r] = side; return   # 画面は基板から浮かせて、電池は基板の横に付けるので、場所を取らない
    if reg:
        occ[side].append((*cy(f), r)); placed[r] = side
        if r[0] in 'UDJ' and side == 'F':   # 1番ピンの印に他の部品が重ならないように
            for q in f.GraphicalItems():
                if q.GetLayer() == p.F_SilkS and q.GetClass() == 'PCB_SHAPE' and q.GetShape() == p.SHAPE_T_POLY: h = q.GetBoundingBox(); occ['F'].append((p.ToMM(h.GetLeft()) - OX, p.ToMM(h.GetTop()) - OY, p.ToMM(h.GetRight()) - OX, p.ToMM(h.GetBottom()) - OY, r + '印'))
        for pad in f.Pads():
            if pad.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH):   # 裏まで抜ける穴と放熱用の銅箔
                q = pad.GetPosition(); h = p.ToMM(max(pad.GetSize().x, pad.GetSize().y)) / 2 + (.25 if p.ToMM(pad.GetDrillSize().x) > .5 else .1); X, Y = p.ToMM(q.x) - OX, p.ToMM(q.y) - OY
                occ['B' if side == 'F' else 'F'].append((X - h, Y - h, X + h, Y + h, r + '穴'))
def center(r, x, y, a=0, side='F'):
    """占有範囲の中心が (x,y) に来るように置く"""
    put(r, 0, 0, a, side, False); c = cy(F[r]); put(r, x - (c[0] + c[2]) / 2, y - (c[1] + c[3]) / 2, a, side)
def keep(x1, y1, x2, y2, side='F', why='空き'): occ[side].append((x1, y1, x2, y2, why))
hit = lambda box, side, gap=.08: occ[side].hit(box, gap)
pos = lambda pad: (p.ToMM(pad.GetPosition().x) - OX, p.ToMM(pad.GetPosition().y) - OY)
pos_fp = lambda r: (round(p.ToMM(F[r].GetPosition().x) - OX, 4), round(p.ToMM(F[r].GetPosition().y) - OY, 4), F[r].GetOrientationDegrees())
served = defaultdict(int)
OFF = sorted((math.hypot(i, j) * .25, i, j) for i in range(-80, 81) for j in range(-80, 81) if math.hypot(i, j) <= 80)
def near(r, anchor=None, side='F', w=None, rot=(0, 90, 180, 270), rad=14, at=None, box=None, step=.25):
    if (r if isinstance(r, str) else '') in DP: return   # 配線のときに場所を決めた部品
    """小さい部品を、つながる相手の端子にできるだけ近い空き場所へ置く"""
    f = F[r]; tg = {}
    if side == 'B' and not f.IsFlipped(): f.Flip(f.GetPosition(), p.FLIP_DIRECTION_LEFT_RIGHT)
    for pad in f.Pads():
        n = pad.GetNetname()
        if not n or short(n) == 'GND' or n in tg: continue
        c = [(q, a) for a in ([anchor] if isinstance(anchor, str) else anchor or placed) if a != r for q in F[a].Pads() if q.GetNetname() == n]
        if not c and anchor: c = [(q, a) for a in placed for q in F[a].Pads() if q.GetNetname() == n]
        if c: tg[n] = c
    use = {}
    for n, c in tg.items():
        wt = (w or {}).get(short(n), 1 if not (short(n) in RAIL and len(tg) > 1) else .15)
        m = min(served[id(q)] if 0 else served[(a, q.GetNumber())] for q, a in c); use[n] = (wt, [(pos(q), a, q.GetNumber()) for q, a in c if served[(a, q.GetNumber())] == m or wt < .5])
    if at is None:
        s = [use[n][1] for n in sorted(use, key=lambda n: -use[n][0])]; at = s[0][0][0] if s and len(s[0]) == 1 else None
        cand = [q[0] for q in s[0]] if s else [(50, 40)]
    else: cand = [at]
    best = None; wm = max([u[0] for u in use.values()] or [1]) if at is None else 1
    for a in rot:
        f.SetOrientationDegrees(a); f.SetPosition(V(0, 0)); c0 = cy(f); pp = [(pos(pad), pad.GetNetname()) for pad in f.Pads()]; ext = max(math.hypot(*q[0]) for q in pp); seen = set()
        for cx, cz in cand:
            for d0, i, j in OFF:
                if d0 > rad or (best and wm * (d0 - ext - .3) * (.05 if at is not None and use else 1) > best[0]): break
                x, y = round(cx / step + i) * step, round(cz / step + j) * step
                if (x, y) in seen: continue
                seen.add((x, y)); bx = (c0[0] + x, c0[1] + y, c0[2] + x, c0[3] + y)
                if bx[0] < .4 or bx[1] < .4 or bx[2] > W_ - .4 or bx[3] > H_ - .4: continue
                if box and not (bx[0] >= box[0] and bx[1] >= box[1] and bx[2] <= box[2] and bx[3] <= box[3]): continue
                cost, who = 0, []
                for nm, (wt, L) in use.items():
                    e = min((math.hypot(px + x - q[0][0], py + y - q[0][1]), q[1], q[2]) for (px, py), pn in pp if pn == nm for q in L); cost += wt * e[0]; who.append((wt, e[1], e[2]))
                if at is not None: cost = d0 if not use else cost + .05 * d0
                if best and cost >= best[0]: continue
                if hit(bx, side): continue
                best = (cost, x, y, a, who)
    assert best, f'{r} を置く場所がない'
    put(r, *best[1:4], side)
    for wt, a, n in best[4]:
        if wt >= .5: served[(a, n)] += 1
    return best[0]
RAIL = {'VBUS_IN', 'VBUS_CHG', 'VSYS', 'VBAT', 'BAT_P', 'LCD_AVDD', 'LCD_VIN', '+5V', '3V3', 'VDD', 'VDDCORE', 'VDD_DDR', 'VDD_SD', 'VDDA', 'VDD_USB', 'VREF_DDR', 'USBH_VBUS', 'GND'}
R = lambda a, b_, pre='C': [f'{pre}{i}' for i in range(a, b_ + 1)]

RN9 = 90
# ───── 大きい部品 ─────
# 画面の上の端は基板の y=7(アンテナの分だけ基板が上に出る)、下の端は y=107。基板の左の端と画面の左の端をそろえる
for i, (x, y) in enumerate(((4, 4), (96, 4), (4, 76), (62.5, 76), (96.2, 55))): put(f'H{i+1}', x, y)
CX, CY = 46, 34
put('U1', CX, CY)
# 上の辺: ボタン、操作用USB、microSD、無線(アンテナが基板の端)、充電用USB
put('U501', 68.5, 10.5); put('J801', 47.5, 8.7, 180); put('J802', 32.6, 3.7, 180); put('J101', 86.4, 3.7, 180)
for s_ in 'FB': keep(56.5, 0, 80.5, 5.7, s_, 'アンテナ')
keep(66, 0, 75, 6.9, 'B', 'アンテナ')
center('SW101', 10.95, 4.9, 90); center('SW102', 17.3, 4.9, 90)
# 左の辺: 拡張端子、機器用USB。下: スピーカー
put('J803', 3.3, 10.2); put('J701', 3.7, 60, 270); put('U701', 13.6, 58, 0); put('LS601', 23.5, 69.5); put('U601', 44.6, 68.6, 180)
DDR = json.load(open(HERE + '/tools/ddr_pose.json')) if os.path.exists(HERE + '/tools/ddr_pose.json') else [69, 34, 0]
put('U301', *DDR); put('U101', 74, 51.6, 0)
# 右の辺: 充電と電池
put('J1001', 94, 32, 90); keep(90.4, 36.3, 93.6, 40.4, 'F', '電池の + の印'); keep(90.4, 23.6, 93.6, 27.7, 'F', '電池の - の印'); put('U1001', 88, 20.5, 0); put('U1002', 82, 11.5, 0); put('U1004', 86.4, 34, 90)
# 画面用の電源は、画面の端子の 41〜46 番の近く
put('U1102', 70, 64, 0)

# ───── 直列抵抗の列 ─────
# 制御線は裏の層で配線するので、抵抗も裏(ST の AN5122 6.3)。5〜8番がCPU側、1〜4番がメモリ側
for i in range(6): put(f'RN30{i+1}', 59.7, 24.6 + i * 2.65, 180, 'B'); q9 = {n.GetNumber(): pos(n) for n in F[f'RN30{i+1}'].Pads()}; assert q9['8'][0] < q9['1'][0] and q9['5'][0] < q9['4'][0], ('抵抗の向き', q9)
put('R201', 57.0, 32.8, 0); put('R302', 66.5, 31.9, 180); put('R304', 66.5, 33.0, 180); put('R301', 72.25, 32.75, 90, 'B')   # ZQ とCKE の抵抗は端子のすぐ横
DP = json.load(open(HERE + '/tools/ddr_parts.json')) if os.path.exists(HERE + '/tools/ddr_parts.json') else {}
for r, v in [q for q in DP.items() if q[0] not in placed]:   # 配線のあとで決めた、メモリ周りのコンデンサの位置。端子1の位置が指定されていれば、合う向きを探す
    for a_ in ([v[2]] if v[2] is not None else (0, 90, 180, 270)):
        put(r, v[0], v[1], a_, v[3], False)
        if v[2] is not None or math.dist(pos(next(q for q in F[r].Pads() if q.GetNumber() == '1'))[:2], v[4]) < .1: put(r, v[0], v[1], a_, v[3]); break
    else: raise SystemExit(f'{r}: 向きが合わない')
for s_ in 'FB': keep(55.3, 23, 68.4, 45, s_, 'メモリの配線')
# 画面: 基板の裏側。ケーブルが画面の下の端で折り返して届く位置に端子を置く。差し口は下向き(ケーブルが来る側)
put('LCD1', 82.45, 57, 180, 'B'); put('BT1', 132.4, 57, 0, 'F'); put('J901', 82.95, 70, 180, 'B'); put('J902', 11.4, 47.5, 180, 'B')
for r, a_, x_ in (('J901', '1', 95.2), ('J901', '50', 70.7), ('J902', '1', 13.65), ('J902', '10', 9.15)):   # 画面の図面の端子の位置と向きに合っているか
    q = {n.GetNumber(): pos(n) for n in F[r].Pads()}; assert abs(q[a_][0] - x_) < .02 and q[a_][1] < q['MP'][1], (r, a_, q[a_], x_)
r_ = sorted((n.GetBoundingBox() for n in F['LCD1'].GraphicalItems() if n.GetClass() == 'PCB_SHAPE'), key=lambda c: c.GetWidth()); assert abs(p.ToMM(r_[0].GetTop() - r_[1].GetTop()) - 4.75) < .1 and abs(p.ToMM(r_[1].GetRight() - r_[0].GetRight()) - 3.57) < .1, '画面の向き(上の縁が基板の上側、見る人の左が基板の右側)'
for i in range(7): put(f'RN90{i+1}', 84.4 + (3 - i) * 2.65, 65.6, RN9, 'B'); q9 = {n.GetNumber(): n.GetPosition() for n in F[f'RN90{i+1}'].Pads()}; assert q9['1'].y > q9['8'].y and q9['1'].x > q9['4'].x, '抵抗の向き'
keep(7.5, 52.5, 15.5, 80, 'B', 'タッチのケーブル'); keep(69, 75, 97, 80, 'B', '画面のケーブル')
LX, LY = 88.6, 69.4; keep(LX - 11, LY - 9.6, LX + 11, LY + 10, 'F', 'マークと名前')

if '--swap' in sys.argv:   # 線の交差が減るように、入れ替えてよい信号の並びを決める
    def hung(cost):
        n = len(cost); INF = 1e9; u = [0] * (n + 1); v = [0] * (n + 1); P = [0] * (n + 1); way = [0] * (n + 1)
        for i in range(1, n + 1):
            P[0] = i; j0 = 0; mv = [INF] * (n + 1); us = [False] * (n + 1)
            while True:
                us[j0] = True; i0 = P[j0]; d = INF
                for j in range(1, n + 1):
                    if not us[j]:
                        c = cost[i0 - 1][j - 1] - u[i0] - v[j]
                        if c < mv[j]: mv[j] = c; way[j] = j0
                        if mv[j] < d: d = mv[j]; j1 = j
                for j in range(n + 1):
                    if us[j]: u[P[j]] += d; v[j] -= d
                    else: mv[j] -= d
                j0 = j1
                if P[j0] == 0: break
            while j0: j1 = way[j0]; P[j0] = P[j1]; j0 = j1
        r = [0] * n
        for j in range(1, n + 1): r[P[j] - 1] = j - 1
        return r
    D = lambda a, c: math.hypot(a[0] - c[0], a[1] - c[1])
    at = lambda r: {short(q.GetNetname()): pos(q) for q in F[r].Pads() if q.GetNetname()}
    num = lambda r: {q.GetNumber(): pos(q) for q in F[r].Pads()}
    out = {}; C_, M_ = at('U1'), num('U301'); sym = {q[2]: q[1] for q in k.pins(k.flat('Memory_RAM', 'MT41K256M16TW')) if q[2].startswith('DQ')}
    best = None
    for lane in ((0, 1), (1, 0)):
        dq, tot = {}, 0
        for li, cb in enumerate(lane):
            cost = [[D(C_[f'DDR_DQ{cb*8+j}'], M_[sym[f'DQ{li*8+i}']]) ** 1.5 for j in range(8)] for i in range(8)]
            for i, j in enumerate(hung(cost)): dq[li * 8 + i] = cb * 8 + j; tot += cost[i][j]
        if not best or tot < best[0]: best = (tot, lane, dq)
    out['lane'], out['dq'] = list(best[1]), {str(a): c for a, c in best[2].items()}
    def packs(key, rns, src, far, pre, prefar, names, n=None):
        slots = [(num(r)['8765'[j]], num(r)['1234'[j]]) for r in rns for j in range(4)][:n]
        a, c = at(src), at(far)
        ex = {}
        r = hung([[D(a[pre + m], s) ** 1.3 + D(e, c[prefar + m]) ** 1.3 for s, e in slots] for m in names]); o = [None] * len(names)
        for i, j in enumerate(r): o[j] = names[i]
        out[key] = o
    AC = [f'A{i}' for i in range(15)] + ['BA0', 'BA1', 'BA2', 'RASN', 'CASN', 'WEN', 'CSN', 'CKE', 'ODT']
    packs('ac', [f'RN30{i}' for i in range(1, 7)], 'U1', 'U301', 'DDR_', 'MEM_', AC)
    json.dump(out, open(HERE + '/tools/swap.json', 'w'), indent=1); print('並び替えを保存'); sys.exit()

import hashlib
key = hashlib.md5((open(os.path.abspath(sys.argv[0])).read() + open(sys.argv[1]).read().split('(components', 1)[1]).encode()).hexdigest(); PJ = HERE + '/tools/placement.json'
old = json.load(open(PJ)) if os.path.exists(PJ) else {}
if old.get('key') == key:
    for r, (x, y, a, side) in old['pos'].items():
        if r not in placed: put(r, x, y, a, side)
else:
    # ───── 小さい部品: 性能に効く順に置く ─────
    # 電源IC: コイル → 入力・出力コンデンサ
    for r, x, y in (('L101', 68, 49), ('L102', 68, 52), ('L103', 80, 52), ('L104', 80, 49)): near(r, 'U101', w={'LX1': 1, 'LX2': 1, 'LX3': 1, 'LX4': 1}, rad=9)
    near('L105', 'U101', w={'LX_BST': 1, 'VSYS': .1})
    for r in ('C103', 'C104', 'C105', 'C106', 'C102', 'C121', 'C120', 'C122', 'C117', 'C118', 'C119', 'C111', 'C115', 'C116'): near(r, 'U101', rad=12)
    for r, l in (('C108', 'L101'), ('C109', 'L101'), ('C110', 'L102'), ('C112', 'L103'), ('C113', 'L104'), ('C114', 'L104')): near(r, l, rad=12)
    near('C107', 'L105', rad=12)
    # 充電IC: 大きな電流が流れる順に近くへ
    near('C1003', 'U1001', w={'CHG_PMID': 1}); near('C1002', 'U1001', w={'VBUS_CHG': 1}); near('L1001', 'U1001', w={'CHG_SW': 1, 'VSYS': .1})
    for r in ('C1005', 'C1006'): near(r, 'U1001', w={'VSYS': 1})
    near('C1007', 'U1001', w={'VBAT': 1}); near('C1001', 'U1001'); near('C1004', 'U1001')
    near('R1010', ['U1001', 'J1001'], w={'VBAT': 1, 'BAT_P': 1}, at=(89.5, 28)); near('F1001', 'J1001', w={'BAT_CONN': 1, 'BAT_P': .1})
    for r in ('C1010', 'C1011', 'R1011'): near(r, 'U1004')
    for r in ('R1001', 'R1002', 'R1003', 'R1005', 'R1004'): near(r, 'U1001')
    near('U1003', 'U1002', w={'CC_OUT1': 1, 'ILIM_15': .3}); near('C1008', 'U1002', w={'VSYS': 1}); near('C1009', 'U1003', w={'VSYS': 1})
    near('R1008', 'U1002', w={'VBUS_DET': 1, 'VBUS_IN': .1}); near('R1009', 'U1002', w={'CC_OUT1': 1, 'VSYS': .1}); near('R1006', 'U1001', w={'CHG_PGN': 1, '3V3': .1}); near('R1012', 'U1004', w={'GAUGE_INTN': 1, '3V3': .1})
    # CPU とメモリの裏側コンデンサ
    B = lambda rs, a, **kw: [near(r, a, 'B', **kw) for r in rs if r not in placed]
    B(['C205'] + R(201, 204) + ['C206'], 'U1'); B(R(207, 221), 'U1'); B(R(224, 232), 'U1'); B(R(233, 244), 'U1'); B(['C222', 'C223'], 'U1', rad=20)
    B(['C316', 'C317'] + R(301, 313), 'U301')
    for r in ('C314', 'C315'):
        if r not in placed: near(r, 'U301', rad=12)
    near('R303', 'U301'); near('R202', 'U1', 'B')
    if 'R301' not in placed: near('R301', 'U301', 'B', rad=8)
    for r in R(318, 323):
        if r not in placed: near(r, 'U301', 'B', at=(70, 38), rad=14)
    # 発振
    near('Y401', 'U1'); near('Y402', 'U1')
    # 画面の照明とタッチ(裏側)
    near('D901', 'J901', 'B', rad=16, w={'BL_A': 1}, box=(88, 44, 99.6, 64)); near('C909', 'D901', 'B', w={'BL_A': 1}, box=(86, 40, 99.6, 64)); near('U901', 'D901', 'B', w={'BL_SW': 1, 'BL_K': .1, 'VSYS': .1, 'TFT_BL': .1}); near('L901', 'U901', 'B', w={'BL_SW': 1, 'VSYS': .1})
    near('R901', ['U901', 'J901'], 'B'); near('C908', 'U901', 'B', w={'VSYS': 1}); near('C910', 'U901', 'B'); near('R902', 'U901', 'B')
    for r in ('C901', 'C902'): near(r, 'J901', 'B', w={'3V3': 1})
    for r in ('C903', 'C904', 'C905', 'C906', 'C907'): near(r, 'J901', 'B', w={'LCD_AVDD': 1})
    for r in R(907, 914, 'R'): near(r, 'J901', 'B', w={'3V3': .05}, rad=20)
    for r in ('C911', 'C912'): near(r, 'J902', 'B', w={'3V3': 1})
    for r in ('R903', 'R904', 'R905', 'R906'): near(r, 'J902', 'B', w={'3V3': .05})
    # 画面用の電源(表)
    near('L1101', 'U1102', w={'LCD_SW': 1, 'LCD_VIN': .1}); near('D1101', 'L1101', w={'LCD_SW': 1, 'LCD_AVDD': .1})
    for r in ('C1119', 'C1120'): near(r, 'D1101', w={'LCD_AVDD': 1})
    near('C1111', 'U1102', w={'LCD_AVDD': 1}); near('C1103', 'U1102', w={'LCD_VIN': 1}); near('C1104', 'L1101', w={'LCD_VIN': 1})
    near('C1107', 'U1102', w={'LCD_DRVN': 1, 'LCD_CN': .1}); near('D1102', 'C1107', w={'LCD_CN': 1}); near('C1108', 'D1102')
    near('C1109', 'U1102', w={'LCD_DRVP': 1, 'LCD_CP': .1}); near('D1103', 'C1109', w={'LCD_CP': 1, 'LCD_CPI': .3}); near('C1110', 'D1103')
    for r in ('C1106', 'R1104', 'R1105', 'C1105', 'R1106', 'R1107', 'R1108', 'R1109', 'R1112', 'C1114', 'C1115', 'C1113', 'R1110', 'R1111', 'C1112', 'C1116', 'C1117', 'C1118'): near(r, 'U1102', w={'LCD_AVDD': .1, 'LCD_VIN': .1, 'LCD_VGL': .1}, rad=18)
    near('U1101', 'U1102', w={'LCD_VIN': 1}, rad=18)
    for r in ('C1102', 'C1101', 'R1102', 'R1101'): near(r, 'U1101', w={'VSYS': 1 if r == 'C1102' else .1})
    near('R1103', 'J901', 'B', rad=20)
    for r in ('R401', 'C401', 'C402'): near(r, ['Y401', 'U1'] if r == 'R401' else 'Y401')
    for r in ('C403', 'C404'): near(r, 'Y402')
    near('C405', 'U1', 'B'); near('C101', 'U1', 'B')
    # 無線
    near('R502', 'U1', w={'WL_CK': 1, 'WL_SCK': .1}); near('RN501', 'U501', w={'VDD': .1}); near('R501', 'U501', w={'VDD': .1})
    for r in ('C501', 'C502', 'C503'): near(r, 'U501', w={'VSYS': 1})
    for r in ('C504', 'C505'): near(r, 'U501', w={'VDD': 1})
    # 音
    for r in ('C601', 'C602'): near(r, 'U601', w={'VSYS': 1})
    near('RN601', 'U1', w={'AMP_BCLK': .02, 'AMP_LRCLK': .02, 'AMP_DIN': .02}, rad=20); near('R601', 'U601', w={'AMP_SD': 1, 'SND_EN': .1})
    # USB-C(機器用)
    near('D701', 'J701', w={'USBH_VBUS': .1}); near('R701', 'U701'); near('C703', 'J701', w={'USBH_VBUS': 1}); near('C704', 'J701', w={'USBH_VBUS': 1})
    near('C702', 'U701', w={'+5V': 1}); near('C701', 'U701', w={'+5V': 1}); near('R702', 'U701', w={'3V3': .1}); near('R703', 'U701', w={'3V3': .1})
    # 電源入口・操作用USB・SD
    near('D102', 'J101', w={'VBUS_IN': .1}); near('F101', 'J101', w={'VBUS_IN': 1, 'VBUS_CHG': .1}); near('D101', 'F101', w={'VBUS_CHG': 1})
    near('D803', 'J802', w={'CON_VBUS': .1}); put('U801', 33, 16.5, 90); 
    for r in ('R804', 'R805'): near(r, 'J802')
    for r in ('R806', 'R807', 'R808', 'C803', 'C804', 'R809', 'R810'): near(r, 'U801')
    near('D801', 'J801'); near('D802', 'J801'); near('RN801', 'J801'); near('C801', 'J801'); near('C802', 'J801'); near('R802', 'U1', w={'SD_CK': 1}); near('R801', 'J801'); near('R803', 'J801'); near('R811', 'U1')
    # 操作部・ランプ・端子
    center('SW401', 15.8, 14.2, 0); near('R402', 'SW401'); center('J401', 14.6, 29, 0)
    put('D1001', 21.1, 2, 90); put('D103', 22.77, 2, 90); put('D401', 24.44, 2, 90); put('D402', 26.11, 2, 90)
    near('R1007', 'D1001'); near('R103', 'D103'); near('R403', 'D401'); near('R404', 'D402'); near('R812', 'J803'); near('R813', 'J803'); near('R101', 'U101'); near('R102', 'U101')
    for r, x, y in (('FID1', 9.5, 10.5), ('FID2', 97, 15), ('FID3', 9.5, 76)): near(r, at=(x, y))
    left = [r for r in F if r not in placed]; assert not left, ('未配置', left)

    json.dump({'key': key, 'pos': {r: (*pos_fp(r), placed[r]) for r in F}}, open(PJ, 'w'))

json.dump(placed, open(sys.argv[2] + '.side', 'w')); p.SaveBoard(sys.argv[2], b); print('配置 完了')
