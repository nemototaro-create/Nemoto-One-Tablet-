"""KiCad 9 の回路図を Python から描くための小さな部品箱。"""
import json, re, uuid

KICAD = '/Applications/KiCad/KiCad.app/Contents/SharedSupport'
NS = uuid.UUID('6f1d5a52-4a0e-4b2c-9c55-1a2b3c4d5e6f')
def uid(*k): return str(uuid.uuid5(NS, '|'.join(map(str, k))))  # 作り直しても同じIDになる

class Q(str): pass  # 引用符つきの文字列

TOK = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()]+))')
def parse(s):
    st = [[]]
    for m in TOK.finditer(s):
        if m.group(1): st.append([])
        elif m.group(2): x = st.pop(); st[-1].append(x)
        elif m.group(3) is not None: st[-1].append(Q(m.group(3)))
        else: st[-1].append(m.group(4))
    return st[0][0]
def dump(x, d=0):
    if isinstance(x, Q): return '"' + x + '"'
    if not isinstance(x, list): return str(x)
    if all(not isinstance(i, list) for i in x): return '(' + ' '.join(dump(i) for i in x) + ')'
    out, pad = '(' + dump(x[0]), '\n' + '\t' * (d + 1)
    for i in x[1:]: out += (pad if isinstance(i, list) else ' ') + dump(i, d + 1)
    return out + '\n' + '\t' * d + ')'
def esc(s): return str(s).replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')

_libs = {}
def lib(name):
    if name not in _libs:
        path = f'{KICAD}/symbols/{name}.kicad_sym' if name != 'linuxpc' else LOCAL
        _libs[name] = {x[1]: x for x in parse(open(path).read()) if isinstance(x, list) and x[0] == 'symbol'}
    return _libs[name]
LOCAL = None

def flat(libname, name):
    """派生部品を展開した、回路図に埋め込める形の記号を返す"""
    s = lib(libname)[name]
    ext = [x for x in s if isinstance(x, list) and x[0] == 'extends']
    if ext:
        base = flat(libname, ext[0][1])
        own = {x[1]: x for x in s if isinstance(x, list) and x[0] == 'property'}
        out = ['symbol', Q(name)]
        for x in base[2:]:
            if isinstance(x, list) and x[0] == 'property' and x[1] in own: x = own[x[1]]
            if isinstance(x, list) and x[0] == 'symbol':
                x = ['symbol', Q(name + '_' + '_'.join(x[1].split('_')[-2:]))] + x[2:]
            out.append(x)
        return out
    return s
def prop(s, k):
    return next((x[2] for x in s if isinstance(x, list) and x[0] == 'property' and x[1] == k), '')
def pins(s):
    """[(unit, 番号, 名前, 種類, x, y, 角度)]"""
    out = []
    for u in s:
        if isinstance(u, list) and u[0] == 'symbol':
            unit = int(u[1].split('_')[-2])
            for p in u:
                if isinstance(p, list) and p[0] == 'pin':
                    d = {q[0]: q for q in p if isinstance(q, list)}
                    x, y, a = (float(v) for v in d['at'][1:4])
                    out.append((unit, str(d['number'][1]), str(d['name'][1]), p[1], x, y, int(a)))
    return out

def rot(px, py, a):
    for _ in range((a // 90) % 4): px, py = -py, px
    return px, -py  # 回路図は下向きが+
r2 = lambda v: round(v + 0.0, 4)
g = lambda v: r2(round(v / 1.27) * 1.27)  # 配線が必ずつながる格子にそろえる

class Project:
    def __init__(s, name, rails):
        s.name, s.rails, s.sheets, s.root = name, set(rails), [], uid(name, 'root')
        s.count, s.netpins = {}, {}
    def ref(s, prefix, sheet):
        k = (prefix, sheet.no); s.count[k] = s.count.get(k, 0) + 1
        return f'{prefix}{sheet.no}{s.count[k]:02d}'

class Sheet:
    def __init__(s, prj, no, file, title, paper='A3'):
        s.prj, s.no, s.file, s.title, s.paper = prj, no, file, title, paper
        s.uuid, s.items, s.syms, s.labels, s.n = uid(prj.name, 'sheet', file), [], {}, [], 0
        prj.sheets.append(s)
    def _id(s, k): s.n += 1; return uid(s.file, s.n, k)
    def text(s, x, y, t, size=1.27, bold=False):
        s.items.append(f'(text "{esc(t)}" (exclude_from_sim no) (at {r2(x)} {r2(y)} 0) (effects (font (size {size} {size}){" (bold yes)" if bold else ""}) (justify left top)) (uuid "{s._id("t")}"))')
    def box(s, x1, y1, x2, y2, title):
        s.items.append(f'(rectangle (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.15) (type dash)) (fill (type none)) (uuid "{s._id("b")}"))')
        s.text(x1 + 1.5, y1 + 1.5, title, 2, True)
    def wire(s, x1, y1, x2, y2):
        if (x1, y1) != (x2, y2):
            s.items.append(f'(wire (pts (xy {r2(x1)} {r2(y1)}) (xy {r2(x2)} {r2(y2)})) (stroke (width 0) (type default)) (uuid "{s._id("w")}"))')
    def junction(s, x, y): s.items.append(f'(junction (at {r2(x)} {r2(y)}) (diameter 0) (color 0 0 0 0) (uuid "{s._id("j")}"))')
    def nc(s, x, y): s.items.append(f'(no_connect (at {r2(x)} {r2(y)}) (uuid "{s._id("n")}"))')
    def label(s, x, y, net, d): s.labels.append((r2(x), r2(y), net, d))

    def sym(s, libid, ref, value, x, y, a=0, unit=1, fp='', fields=None, rp=None, vp=None, size=1.27, just='', extra=''):
        l, n = libid.split(':'); f = flat(l, n)
        if libid not in s.syms:
            s.syms[libid] = ['symbol', Q(libid)] + f[2:]
        fp = fp or prop(f, 'Footprint')
        x, y = r2(x), r2(y); rp = rp or (x, y - 5); vp = vp or (x, y + 5)
        eff = lambda hide=False: f'(effects (font (size {size} {size})){f" (justify {just})" if just else ""}{" (hide yes)" if hide else ""})'
        ta = 90 if a in (90, 270) else 0  # 横向き部品でも文字は水平に
        o = f'(symbol (lib_id "{libid}") (at {x} {y} {a}) (unit {unit}) (exclude_from_sim no) (in_bom {"no" if ref[0]=="#" or ref.startswith(("H","FID")) else "yes"}) (on_board {"no" if ref[0]=="#" else "yes"}) (dnp {"yes" if (fields or {}).get("取付") == "なし" else "no"}) (uuid "{uid(s.file,"sym",ref,unit)}")'
        o += f' (property "Reference" "{ref}" (at {r2(rp[0])} {r2(rp[1])} {ta}) {eff(ref[0]=="#")})'
        o += f' (property "Value" "{esc(value)}" (at {r2(vp[0])} {r2(vp[1])} {ta}) {eff()})'
        o += f' (property "Footprint" "{fp}" (at {x} {y} 0) {eff(True)})'
        o += f' (property "Datasheet" "{esc(prop(f,"Datasheet"))}" (at {x} {y} 0) {eff(True)})'
        for k, v in (fields or {}).items(): o += f' (property "{k}" "{esc(v)}" (at {x} {y} 0) {eff(True)})'
        ps = pins(f)
        for p in ps: o += f' (pin "{p[1]}" (uuid "{uid(s.file,ref,unit,p[1])}"))'
        o += f' (instances (project "{s.prj.name}" (path "/{s.prj.root}/{s.uuid}" (reference "{ref}") (unit {unit})))))'
        s.items.append(o)
        return [(p[1], p[2], p[3], *(r2(v) for v in (x + rot(p[4], p[5], a)[0], y + rot(p[4], p[5], a)[1])), (p[6] + a) % 360) for p in ps if p[0] in (0, unit)]

    def power(s, net, x, y, a=0):
        s.pw = getattr(s, 'pw', 0) + 1; ref = f'#PWR{s.no}{s.pw:03d}'
        if net == 'GND':
            dx, dy = {0: (0, 3.8), 90: (3.8, 0), 180: (0, -3.8), 270: (-3.8, 0)}[a]
            s.sym('power:GND', ref, net, x, y, a, vp=(x + dx, y + dy), size=1)
        else: s.sym('power:+3V3', ref, net, x, y, a, vp=(x, y - 3.6), size=1)
        s.track(net, None)
    def flag(s, net, x, y):
        x, y = g(x), g(y); s.fl = getattr(s, 'fl', 0) + 1; ref = f'#FLG{s.no}{s.fl:02d}'
        s.sym('power:PWR_FLAG', ref, 'PWR_FLAG', x, y, 0, vp=(x, y - 4), size=1)
        if net == 'GND': s.wire(x, y, x, y + 2.54); s.power('GND', x, y + 2.54)
        elif net in s.prj.rails: s.wire(x, y, x + 5.08, y); s.power(net, x + 5.08, y)
        else: s.wire(x, y, x + 5.08, y); s.label(x + 5.08, y, net, 0); s.track(net, None)
    def track(s, net, pin): s.prj.netpins.setdefault(net, []).append((s.file, pin))

    def attach(s, x, y, a, net, stub=2.54, who=''):
        """ピンの先に短い線と名札(または電源・GND記号)を付ける。a はピンの向き"""
        dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[a]
        if net == 'NC': s.nc(x, y); return
        ex, ey = x + dx * stub, y + dy * stub
        s.wire(x, y, ex, ey)
        if net == 'GND': s.power('GND', ex, ey, {(-1, 0): 270, (1, 0): 90, (0, 1): 0, (0, -1): 180}[(dx, dy)])
        else: s.label(ex, ey, net, {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[(dx, dy)])
        s.track(net, who)

    def ic(s, libid, prefix, value, x, y, nets, unit=1, ref=None, fp='', stub=2.54, fields=None, rp=None, vp=None, far=()):
        """far: 隣の名札と重ならないように線を長く引き出すピン"""
        x, y = g(x), g(y); ref = ref or s.prj.ref(prefix, s); seen, used = {}, set()
        names = {p[2] for p in pins(flat(*libid.split(':')))}
        rects = [(float(q[1][1]), float(q[1][2]), float(q[2][1]), float(q[2][2])) for u in flat(*libid.split(':')) if isinstance(u, list) and u[0] == 'symbol' and int(u[1].split('_')[-2]) in (0, unit) for q in u if isinstance(q, list) and q[0] == 'rectangle']
        if rects and libid.split(':')[0] not in ('Switch', 'Mechanical') and libid != 'Device:Speaker':
            lx, ty = x + min(min(q[0], q[2]) for q in rects), y - max(max(q[1], q[3]) for q in rects)
            tops = [x + q[4] for q in pins(flat(*libid.split(':'))) if q[0] in (0, unit) and q[6] == 270]
            if tops and min(tops) - lx < 12: lx = max(tops) + 2.5
            rp, vp, just = (lx, ty - 3.4), (lx, ty - 1.4), 'left'
        else: just = ''
        for num, name, typ, px, py, a in s.sym(libid, ref, value, x, y, 0, unit, fp, fields, rp=rp, vp=vp, just=just):
            key = name if name in nets else num if num in nets else None
            if key == num != name: assert num not in names, f'{ref} {num} は番号とも名前とも読める'
            if key is None:
                if typ == 'no_connect' or typ == 'free': net = 'NC'
                else: raise KeyError(f'{ref} pin {num} {name} の接続先が未定義')
            else: net = nets[key]; used.add(key)
            if (px, py) in seen:
                assert seen[(px, py)] == net, f'{ref} 重なったピンの接続先が違う {num}'; continue
            seen[(px, py)] = net
            if typ == 'no_connect' and net == 'NC': continue
            s.attach(px, py, a, net, 12.7 if num in far else stub, f'{ref}.{num}')
        assert used == set(nets), f'{ref} 使われない指定: {set(nets)-used}'
        return ref

    def two(s, kind, value, x, y, a_net, b_net, ref=None, fp='', fields=None):
        """横置きの2端子部品。左が1番ピン"""
        libid, pre, dfp = KINDS[kind]; x, y = g(x), g(y)
        a = 0 if kind in ('LED', 'XTAL2', 'TVS', 'SCH') else 90
        ref = ref or s.prj.ref(pre, s)
        for num, _, _, px, py, pa in s.sym(libid, ref, value, x, y, a, fp=fp or dfp, fields=fields, rp=(x, y - 1.9), vp=(x, y + 1.95), size=1):
            s.attach(px, py, pa, a_net if num == '1' else b_net, 2.54, f'{ref}.{num}')
        return ref
    def rows(s, x, y, items, pitch=5.08):
        for i, it in enumerate(items): s.two(it[0], it[1], x, y + i * pitch, *it[2:4], fp=it[4] if len(it) > 4 else '')
    def bank(s, x, y, net, vals, gnd='GND', pitch=7.62):
        """電源とGNDの間に並ぶコンデンサ"""
        x, y = g(x), g(y)
        for i, v in enumerate(vals):
            cx = x + i * pitch; val, fp = v if isinstance(v, tuple) else (v, 'Capacitor_SMD:C_0402_1005Metric')
            ref = s.prj.ref('C', s)
            s.sym('Device:C_Small', ref, val, cx, y, fp=fp, rp=(cx + 1.2, y - 1), vp=(cx + 1.2, y + 1), size=1, just='left')
            if i: s.wire(cx - pitch, y - 2.54, cx, y - 2.54); s.wire(cx - pitch, y + 2.54, cx, y + 2.54)
            if 0 < i < len(vals) - 1: s.junction(cx, y - 2.54); s.junction(cx, y + 2.54)
            s.track(net, ref); s.track(gnd, ref)
        s.wire(x, y - 2.54, x, y - 3.81); s.wire(x, y + 2.54, x, y + 3.81)
        if len(vals) > 1: s.junction(x, y - 2.54); s.junction(x, y + 2.54)
        if net in s.prj.rails: s.power(net, x, y - 3.81)
        else: s.label(x, y - 3.81, net, 90)
        s.power('GND', x, y + 3.81)
    def pack(s, value, x, y, left, right):
        x, y = g(x), g(y); ref = s.prj.ref('RN', s); m = dict(zip('8765', left)) | dict(zip('1234', right))
        for num, _, _, px, py, pa in s.sym('Device:R_Pack04', ref, value, x, y, 90, fp='Resistor_SMD:R_Array_Convex_4x0402', rp=(x, y - 8.2), vp=(x, y + 7), size=1):
            s.attach(px, py, pa, m[num], 2.54, f'{ref}.{num}')
        return ref
    def xtal4(s, value, x, y, a_net, b_net, fp, fields=None):
        x, y = g(x), g(y); ref = s.prj.ref('Y', s)
        for num, _, _, px, py, pa in s.sym('Device:Crystal_GND24', ref, value, x, y, fp=fp, rp=(x + 6, y - 4), vp=(x + 8, y + 4), size=1, fields=fields):
            s.attach(px, py, pa, {'1': a_net, '3': b_net}.get(num, 'GND'), 2.54, f'{ref}.{num}')

    def render(s, page, glob):
        out = [f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{uid(s.file,"file")}") (paper {s.paper if s.paper.startswith(chr(34)) else chr(34)+s.paper+chr(34)})',
               f'(title_block (title "{esc(s.title)}") (date "2026-12-25") (rev "0.1") (company "NEMOTO ONE") (comment 1 "試作前の設計。発注前に第三者の確認が必要"))',
               '(lib_symbols ' + '\n'.join(dump(v, 1) for v in s.syms.values()) + ')']
        out += s.items
        for x, y, net, d in s.labels:
            j = {0: 'left', 90: 'left', 180: 'right', 270: 'right'}[d]
            if net in glob: out.append(f'(global_label "{esc(net)}" (shape {"input" if net in s.prj.rails else "bidirectional"}) (at {x} {y} {d}) (effects (font (size 1.27 1.27)) (justify {j})) (uuid "{s._id("g")}"))')
            else: out.append(f'(label "{esc(net)}" (at {x} {y} {d}) (effects (font (size 1.27 1.27)) (justify {j} bottom)) (uuid "{s._id("l")}"))')
        out.append('(embedded_fonts no))')
        return '\n'.join(out) + '\n'

KINDS = {
    'R': ('Device:R_Small', 'R', 'Resistor_SMD:R_0402_1005Metric'),
    'C': ('Device:C_Small', 'C', 'Capacitor_SMD:C_0402_1005Metric'),
    'L': ('Device:L_Small', 'L', 'Inductor_SMD:L_1008_2520Metric'),
    'FB': ('Device:FerriteBead_Small', 'FB', 'Inductor_SMD:L_0603_1608Metric'),
    'F': ('Device:Fuse', 'F', 'Fuse:Fuse_1206_3216Metric'),
    'LED': ('Device:LED', 'D', 'LED_SMD:LED_0603_1608Metric'),
    'SCH': ('Device:D_Schottky', 'D', 'Diode_SMD:D_SOD-123'),
    'TVS': ('Diode:SMF5V0A', 'D', 'Diode_SMD:D_SMF'),
    'XTAL2': ('Device:Crystal', 'Y', 'Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm'),
}

def save(prj, outdir, overview):
    where = {}
    for net, ps in prj.netpins.items(): where[net] = {f for f, _ in ps}
    glob = {n for n, f in where.items() if len(f) > 1} | prj.rails | {'GND'}
    single = [n for n, ps in prj.netpins.items() if len([p for p in ps if p[1]]) < 2]
    for i, s in enumerate(prj.sheets): open(f'{outdir}/{s.file}', 'w').write(s.render(i + 2, glob))
    o = [f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{prj.root}") (paper "A3")',
         '(title_block (title "全体構成") (date "2026-12-25") (rev "0.1") (company "NEMOTO ONE") (comment 1 "試作前の設計。発注前に第三者の確認が必要"))', '(lib_symbols)']
    o += overview
    for i, s in enumerate(prj.sheets):
        x, y = 30 + (i % 4) * 92, 90 + (i // 4) * 62
        o.append(f'(sheet (at {x} {y}) (size 78 38) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (stroke (width 0.25) (type solid)) (fill (color 255 255 229 1.0)) (uuid "{s.uuid}")'
                 f' (property "Sheetname" "{esc(s.title)}" (at {x} {y-1.5} 0) (effects (font (size 2 2)) (justify left bottom))) (property "Sheetfile" "{s.file}" (at {x} {y+39.5} 0) (effects (font (size 1.27 1.27)) (justify left top)))'
                 f' (instances (project "{prj.name}" (path "/{prj.root}" (page "{i+2}")))))')
    o.append('(sheet_instances (path "/" (page "1"))) (embedded_fonts no))')
    open(f'{outdir}/{prj.name}.kicad_sch', 'w').write('\n'.join(o) + '\n')
    return single
