"""見積もりを作る。 python3 tools/estimate.py  (linux-pc フォルダで実行)
入力: 部品表.csv と、下の値段の表。
出力: 見積もり.xlsx(式入り)、見積もり.md、製造データ/実装用部品表_BOM.csv
値段は 2026-12-25 に見たもの。確かさ: A=その日にページで見た値段 / B=似た品、別の数量、別の国の店の値段 / C=自分の推測"""
import csv, re, math, zipfile
from xml.sax.saxutils import escape

DAY = '2026-12-25'
# 値と形 → (候補の型番, LCSCの番号, 1個のドル, 在庫, 確かさ, 気をつけること)
R4 = lambda code, lcsc, usd, stock, note='': (f'0402WGF{code}TCE', lcsc, usd, stock, 'A', note)
CAP = 'かかる電圧で容量が減る分を確認する'
P = {
 ('10n', '0402'): ('CL05B103KB5NNNC', 'C15195', .0041, 4062452, 'A', ''), ('4.7u', '0402'): ('CL05A475MP5NRNC', 'C23733', .0168, 3669937, 'A', '10V品。' + CAP),
 ('10u', '0603'): ('CL10A106KP8NNNC', 'C19702', .0297, 8341160, 'A', '10V品。' + CAP), ('22u', '0603'): ('CL10A226MP8NUNE', 'C86295', .0335, 811812, 'A', '10V品。' + CAP),
 ('1u', '0402'): ('CL05A105KA5NQNC', 'C52923', .0081, 11850151, 'A', '25V品'), ('2.2u', '0402'): ('CL05A225MQ5NSNC', 'C12530', .0054, 2595986, 'A', '6.3V品。' + CAP),
 ('100n', '0402'): ('CL05B104KO5NNNC', 'C1525', .0043, 41773832, 'A', '16V品。画面用の電源で高い電圧がかかる所がないか確認する'), ('1n', '0402'): ('CL05B102KB5NNNC', 'C14442', .0043, 885286, 'A', ''),
 ('6.8p', '0402'): ('0402CG6R8C500NT', 'C1576', .0027, 153193, 'A', ''), ('1u 25V', '0603'): ('CL10A105KA8NNNC', 'C5673', .0278, 6018642, 'A', ''),
 ('330n 50V', '0603'): ('TCC0603X7R334K500CT', 'C282682', .0145, 244210, 'A', ''), ('4.7u', '0603'): ('CL10A475KO8NNNC', 'C19666', .0297, 2935942, 'A', '16V品'),
 ('4.7u 50V', '1206'): ('CL31A475KBHNNNE', 'C12881', .1015, 5080, 'A', ''), ('220n', '0402'): ('CL05B224KO5NNNC', 'C16772', .0054, 714495, 'A', '16V品'),
 ('47n', '0402'): ('CC0402KRX7R9BB473', 'C272875', .004, 422590, 'A', ''), ('10u 25V', '0805'): ('CL21A106KAYNNNE', 'C15850', .0692, 8859910, 'A', ''),
 ('470n', '0402'): ('CL05A474KP5NNNC', 'C47339', .0117, 513413, 'A', '10V品'), ('27p', '0402'): ('CL05C270JB5NNNC', 'C86287', .0094, 27831, 'A', ''),
 ('470p', '0402'): ('CL05B471KB5NNNC', 'C26412', .0124, 64879, 'A', ''), ('22p', '0402'): ('CL05C220JB5NNNC', 'C70464', .011, 33129, 'A', ''),
 ('1.5k', '0402'): R4('1501', 'C25867', .0029, 1298676), ('1k', '0402'): R4('1001', 'C11702', .0036, 19496553), ('240 1%', '0402'): R4('2400', 'C25094', .0016, 308212),
 ('3k 1%', '0402'): R4('3001', 'C25784', .0023, 311263), ('100 1%', '0402'): R4('1000', 'C25076', .0012, 7728457), ('100', '0402'): R4('1000', 'C25076', .0012, 7728457),
 ('10k', '0402'): R4('1002', 'C25744', .0033, 36841069), ('0', '0402'): R4('0000', 'C17168', .0011, 12477451), ('47k', '0402'): R4('4702', 'C25792', .0026, 3726952),
 ('22', '0402'): R4('220J', 'C25092', .0021, 6261335), ('634k 1%', '0402'): R4('6343', 'C270588', .0008, 18959), ('100k 1%', '0402'): R4('1003', 'C25741', .0015, 14708148),
 ('100k', '0402'): R4('1003', 'C25741', .0015, 14708148), ('5.1k', '0402'): R4('5101', 'C25905', .0024, 8508723), ('22.1k 1%', '0402'): R4('2212', 'C43473', .0016, 444553),
 ('47.5k 1%', '0402'): R4('4752', 'C25896', .0022, 49834), ('2.2k', '0402'): R4('2201', 'C25879', .0011, 4773658), ('1.2 1%', '0603'): ('0603WAF120KT5E', 'C21389', .0037, 14925, 'A', ''),
 ('562 1%', '0402'): R4('5620', 'C423153', .0007, 6302), ('953 1%', '0402'): R4('9530', 'C113475', .0014, 10801), ('536 1%', '0402'): R4('5360', 'C423158', .0013, 9200),
 ('9.76k 1%', '0402'): R4('9761', 'C270420', .0021, 13785, '充電を止める温度を決める抵抗。別の値に替えない'), ('1M 1%', '0402'): R4('1004', 'C26083', .0024, 3557523),
 ('887k 1%', '0402'): ('RC0402FR-07887KL', 'C137930', .0014, 8925, 'A', ''), ('200k', '0402'): R4('2003', 'C25764', .0018, 2401555), ('200k 1%', '0402'): R4('2003', 'C25764', .0018, 2401555),
 ('10m 1% 1W', '1206'): ('HoLR1206-1W-10mR-1%-75ppm', 'C601097', .0574, 51127, 'A', ''), ('750k 1%', '0402'): R4('7503', 'C122545', .0024, 145272), ('102k 1%', '0402'): R4('1023', 'C26991', .0018, 149786),
 ('150k 1%', '0402'): R4('1503', 'C25755', .0014, 551936), ('73.2k 1%', '0402'): R4('7322', 'C26986', .0015, 87549), ('33k', '0402'): R4('3302', 'C25779', .0059, 1502863),
 ('33', '4x0402'): ('4D02WGJ0330TCE', 'C25501', .0084, 105107, 'A', ''), ('47k', '4x0402'): ('4D02WGJ0473TCE', 'C2028', .006, 12898, 'A', ''), ('22', '4x0402'): ('4D02WGJ0220TCE', 'C25499', .0052, 438771, 'A', ''),
 'SMF5.0A': ('SMF5.0A', 'C193402', .0305, 347672, 'A', '売り場の形の名前は SOD-123FL。基板の形 D_SMF と寸法を照らし合わせる'), 'USBLC6-2SC6': ('USBLC6-2SC6', 'C2687116', .0479, 156702, 'A', '同じ名前の別メーカー品。速い信号なので静電容量を確認する'),
 '緑': ('19-217/G7C-AN1P2/6T', 'C2986030', .0157, 1514226, 'A', '2Vで光る黄緑。3.3Vで使うので、3Vの緑は選ばない'), '赤': ('KT-0603R', 'C2286', .0077, 9015688, 'A', ''), '橙': ('XL-1608UOC-06', 'C965800', .0072, 386740, 'A', ''),
 'TPD4E05U06': ('TPD4E05U06DQAR', 'C138714', .0836, 43302, 'A', ''), 'MBR0540': ('MBR0540T1G', 'C21353', .061, 218724, 'A', ''), 'BAT54S': ('BAT54S', 'C408389', .0197, 840556, 'A', ''),
 '3A': ('12H1300C', 'C182445', .0423, 105193, 'A', '切れ方の速さを確認する'), '4A': ('JFC1206-1400FS', 'C136349', .0648, 37883, 'A', '切れ方の速さを確認する'),
 'USB-C': ('USB4105-GF-A', 'C3020560', 1.0228, 721, 'A', ''), 'microSD': ('DM3AT-SF-PEJM5', 'C114218', 1.3966, 2044, 'A', ''),
 'FH12-50S': ('FH12-50S-0.5SH(55)', 'C202116', .8622, 1646, 'A', ''), 'FH12-10S': ('FH12-10S-0.5SH(55)', 'C506791', .5114, 1819, 'A', ''), '電池': ('504050-0391', 'C17265920', .7868, 19953, 'A', ''),
 '1uH': ('DFE252012F-1R0M=P2', 'C435392', .1117, 82416, 'A', '飽和 4.7A / 温度 3.3A'), '10uH': ('CBC3225T100KR', 'C90321', .1684, 20441, 'A', '0.9A品。設計の目安は1A。高さ2.5mmは画面とのすき間に関わる'), '4.7uH': ('APH252010T4R7M', 'C5349608', .0886, 36537, 'A', ''),
 '電源': ('TL3342F160QG', 'C2886898', 1.038, 1, 'B', '在庫が1個しかない。別の店で探す'), 'リセット': ('TL3342F160QG', 'C2886898', 1.038, 1, 'B', '在庫が1個しかない。別の店で探す'), '起動元の切替': ('CVS-03B', 'C7236878', 3.0225, 29, 'A', '在庫が少ない'),
 'STM32MP157DAA1': ('STM32MP157DAA1', '', 20.57, None, 'A', 'ST の公式の店の 1〜9個の値段。LCSC の在庫は5個と少ない(C2969808)'), 'STPMIC1A': ('STPMIC1APQR', 'C2156052', 4.5961, 271, 'A', ''),
 'MT41K256M16TW-107': ('MT41K256M16TW-107:P', 'C253882', 23.031, 1606, 'A', ''), 'Sterling-LWB+ 453-00085': ('453-00085C', '', 7.46, None, 'B', 'DigiKey の 453-00085R(リール品)の値段。1個だけ買うときの値段は未確認'),
 'MAX98357AETE': ('MAX98357AETE+T', 'C910544', 1.3261, 32882, 'A', ''), 'TPS25810': ('TPS25810RVCR', 'C473913', .7016, 6961, 'A', ''), 'CP2102N-A02-GQFN24': ('CP2102N-A02-GQFN24R', 'C969151', 1.9883, 11521, 'A', ''),
 'TPS61165DBV': ('TPS61165DBVR', 'C58756', .8393, 11957, 'A', ''), 'BQ25606': ('BQ25606RGER', 'C374063', 2.244, 4156, 'A', ''), 'TUSB320': ('TUSB320RWBR', '', 2.43, 3256, 'A', 'DigiKey の1個の値段。名前の似た TUSB320LAI / HI / I は端子の働きが違うので替えない'),
 'SN74LVC1G07': ('SN74LVC1G07DCKR', 'C19829628', .0559, 2480, 'A', ''), 'BQ27441-G1A': ('BQ27441DRZT-G1A', 'C2864880', 2.8095, 267, 'A', 'BQ27441DRZR-G1A と中身は同じで、巻きの大きさが違う。末尾 G1B は電池の種類が違うので替えない'),
 'TPS22917DBV': ('TPS22917DBVR', 'C2681320', .3705, 20005, 'A', ''), 'TPS65150': ('TPS65150RGER', 'C468258', 2.4292, 29, 'A', '在庫が29個しかない'),
 '24MHz NX2016SA': ('NX2016SA-24MHZ-STD-CZS-2', 'C843257', .4426, 172, 'B', '8pF 品のはずだが、資料で未確認。在庫の多い CS08891 は 6pF なので替えない'), '32.768kHz': ('Q13FC13500002', 'C48615', .1874, 34361, 'A', '7pF 品のはず。資料で確認する')}
HAND = {'LCD1', 'BT1', 'LS601'}     # 機械では載せない
XRAY = {'U1', 'U301', 'U501', 'U101', 'U601', 'U701', 'U801', 'U1001', 'U1002', 'U1004', 'U1102', 'D801', 'D802'}   # 端子が下に隠れる部品
JOINTS = 1605                      # 機械で付ける端子の数(基板ファイルから数えた)

rows = list(csv.reader(open('部品表.csv', encoding='utf-8-sig')))[1:]
bom = {}
for ref, val, mpn, form, n in rows:
    if ref.split(',')[0] in HAND: continue
    size = '4x0402' if '4x0402' in form else (re.search(r'_(0402|0603|0805|1206)_', form) or [0, ''])[1]
    k = (val, size) if ref[0] in 'RC' else next(x for x in P if isinstance(x, str) and (val == x or val.split(' ')[0] == x or val.startswith(x)))
    part = P[k]; e = bom.setdefault(part[0], [[], [], form.split(':')[1], 0, part]); e[0].append(ref); e[1].append(val) if val not in e[1] else 0; e[3] += int(n)
bom = sorted(bom.values(), key=lambda e: -e[4][2] * e[3])
def spread(g):   # 「C117-C119」を1つずつに広げる
    for x in g.split(','):
        m = re.match(r'([A-Z]+)(\d+)-[A-Z]+(\d+)$', x)
        yield from (f'{m[1]}{i}' for i in range(int(m[2]), int(m[3]) + 1)) if m else (x,)
refs = [r for e in bom for g in e[0] for r in spread(g)]
total = sum(e[3] for e in bom); xray = len(XRAY)

# ───── 表計算 ─────
class Sheet:
    def __init__(s, name, widths): s.name, s.widths, s.cells, s.merge, s.r = name, widths, {}, [], 0
    def row(s, vals, style=None, h=None):
        s.r += 1
        for i, v in enumerate(vals):
            if v is None: continue
            st = style[i] if isinstance(style, (list, tuple)) else style
            s.cells[s.r, i] = (v, st or 'text')
        return s.r
col = lambda i: chr(65 + i)
STY = ['text', 'title', 'head', 'yen', 'usd', 'usd4', 'int', 'inyen', 'innum', 'inpct', 'inusd', 'total', 'totalyen', 'note', 'center', 'pct', 'link', 'linkusd', 'warn']
SRC = {
 'jlc': ('JLCPCB の見積もりページ(ログインもファイルの送信もせず、条件だけ入れて表示)', 'https://cart.jlcpcb.com/quote'), 'asm': ('JLCPCB 実装の料金表(2026-10-22 更新)', 'https://jlcpcb.com/help/article/pcb-assembly-price'),
 'lcsc': ('JLCPCB/LCSC の部品の値段(非公式の検索サイト jlcsearch で見た値)', 'https://jlcsearch.tscircuit.com/'), 'st': ('ST 公式の店 STM32MP157DAA1', 'https://estore.st.com/en/stm32mp157daa1-cpn.html'),
 'tusb': ('DigiKey TUSB320RWBR', 'https://www.digikey.com/en/products/detail/texas-instruments/TUSB320RWBR/5297640'), 'lwb': ('RS 無線モジュール 453-00085', 'https://uk.rs-online.com/web/p/rf-modules/2458269'),
 'lwb2': ('DigiKey 無線モジュール 453-00085', 'https://www.digikey.co.uk/en/products/detail/ezurio/453-00085-K1/15850989'), 'lcd': ('BuyDisplay 7インチ画面', 'https://www.buydisplay.com/7-inch-1024x600-ips-tft-lcd-display-high-brightness-full-viewing-angle'), 'spk': ('DigiKey(メキシコ) AS02508MS', 'https://www.digikey.com.mx/en/products/detail/pui-audio-inc/AS02508MS/21531551'),
 'bat': ('Zaitronics(オーストラリア) 606090 電池 16.90豪ドル。表示は「在庫なし」。値段の目安にだけ使った', 'https://zaitronics.com.au/products/3-7v-4000mah-lipo-battery-lithium-polymer-606090-3-pin'),
 'petg': ('Printed Solid Prusament PETG V0 1kg(通常 69.99ドル、割引中 59.49ドル)', 'https://www.printedsolid.com/products/prusament-petg-v0-natural-1kg-nfc'), 'fx': ('円とドルの両替の値(2026-12-24 ごろ)', 'https://tradingeconomics.com/japan/currency')}

J = Sheet('条件', [38, 14, 60]); J.row(['条件(黄色の欄を変えると、全部計算し直します)'], 'title'); J.row(['項目', '値', '説明'], 'head')
IN = {}
def cond(key, name, v, st, why): IN[key] = f"条件!$B${J.row([name, v, why], ['text', st, 'note'])}"
cond('fx', '1ドルの円', 161.8, 'innum', SRC['fx'][0]); cond('asm', '部品を載せる基板の枚数', 2, 'innum', '1枚は予備。基板そのものは5枚で1組の値段'); cond('unit', '完成させる台数', 1, 'innum', '画面、電池、ケースの数')
cond('spare', '部品の予備', .1, 'inpct', '機械に付けるときに失う分。自分で決めた値'); cond('small', '小物の最低の個数', 20, 'innum', '抵抗やコンデンサなど1個20円未満の部品。自分で決めた値')
cond('tax', '輸入のときの消費税', .1, 'inpct', '海外から買う物と送料の全額にかけた、高めの見方。個人輸入では安くなることがある'); cond('cont', '予備費', .2, 'inpct', '追加の料金、値上がり、買い直しの分。自分で決めた値')
for k, lo, hi, why in (('A', .95, 1.1, 'その日にページで見た値段'), ('B', .8, 1.4, '似た品、別の数量、別の国の店の値段'), ('C', .5, 2.0, '自分の推測。注文の前に必ず調べる')):
    cond(k + 'lo', f'確かさ {k} の低め', lo, 'inpct', why); cond(k + 'hi', f'確かさ {k} の高め', hi, 'inpct', '幅は自分で決めた値')

B = Sheet('部品', [30, 20, 26, 27, 12, 8, 8, 10, 11, 10, 7, 52]); B.row([f'基板に機械で載せる部品({total}個、{len(bom)}種類)'], 'title')
B.row(['型番は「候補」で、資料との照合はまだです。注文の前に、電圧・大きさ・端子の並びを確かめてください。'], 'note')
B.row(['記号', '値', '形', '候補の型番', 'LCSC番号', '1台の数', '買う数', '1個 ドル', '小計 ドル', '在庫', '確かさ', '気をつけること'], 'head'); b0 = B.r + 1
for refs_, vals, form, n, (mpn, lcsc, usd, stock, rank, note) in bom:
    r = B.r + 1
    buy = f'=MAX({IN["small"]},ROUNDUP(F{r}*{IN["asm"]}*(1+{IN["spare"]}),0))' if usd < .125 else f'=ROUNDUP(F{r}*{IN["asm"]},0)'
    B.row([','.join(refs_), ' / '.join(vals), form, mpn, lcsc or '取り寄せ', n, buy, usd, f'=G{r}*H{r}', stock if stock is not None else '未確認', rank, note], ['text', 'text', 'text', 'text', 'center', 'int', 'int', 'inusd', 'usd', 'int', 'center', 'note'])
b1 = B.r; B.row(['合計', None, None, None, None, f'=SUM(F{b0}:F{b1})', f'=SUM(G{b0}:G{b1})', None, f'=SUM(I{b0}:I{b1})'], ['total', 'total', 'total', 'total', 'total', 'total', 'total', 'total', 'usd'])

C = Sheet('費用', [18, 46, 9, 12, 13, 9, 13, 13, 66]); C.row(['費用の内訳'], 'title'); C.row(['区分', '項目', '数', '単価 ドル', '小計 円', '確かさ', '低め 円', '高め 円', '根拠'], 'head'); c0 = C.r + 1; ABROAD = []
def cost(kind, name, n, usd, rank, why, yen=None, abroad=True):
    r = C.r + 1; lo = f'=E{r}*{IN[rank + "lo"]}'; hi = f'=E{r}*{IN[rank + "hi"]}'
    C.row([kind, name, n, usd, f'=C{r}*D{r}*{IN["fx"]}' if yen is None else (yen if isinstance(yen, str) else f'=C{r}*{yen}'), rank, lo, hi, why], ['text', 'text', 'int', 'usd', 'yen', 'center', 'yen', 'yen', 'note'])
    if abroad: ABROAD.append(r)
A_, U_ = f'={IN["asm"]}', f'={IN["unit"]}'
cost('1 基板', '6層基板 100×80mm 5枚', 1, 154.84, 'A', 'JLCPCB の表示額。青、1.6mm、金めっき、穴0.2mm(埋めてふた)、線の太さの管理あり、7〜8日。内訳: 基本32.00(特別価格の表示)、金めっき17.50、材料3.51、青33.10、太さの管理33.08、穴17.53、検査17.07、確認1.05')
cost('1 基板', '送料(UPS)', 1, 25.68, 'B', '基板だけ 0.26kg のときの表示額。部品を載せると変わる')
cost('2 部品を載せる', '準備(両面)', 1, 51.12, 'A', 'JLCPCB の料金表'); cost('2 部品を載せる', 'はんだの型(両面)', 1, 16.42, 'A', 'JLCPCB の料金表'); cost('2 部品を載せる', '固定する台', 1, 16.42, 'A', 'JLCPCB の料金表(1〜29枚)')
cost('2 部品を載せる', '機械で付ける端子', f'={JOINTS}*{IN["asm"]}', .0016, 'A', f'1枚あたり {JOINTS}か所。JLCPCB の料金表'); cost('2 部品を載せる', '部品の種類ごとの準備', f'=COUNTA(部品!D{b0}:D{b1})', 1.53, 'A', 'JLCPCB の料金表(1種類あたり)')
n_x = f'{xray}*{IN["asm"]}'; cost('2 部品を載せる', '端子が隠れる部品のX線検査', f'={n_x}', f'=IF({n_x}<=10,1.64,IF({n_x}<=50,0.82,0.49))', 'A', f'1枚あたり {xray}個。JLCPCB の料金表。数で単価が変わる')
cost('2 部品を載せる', 'USB-C の足の手はんだ', 1, f'=3.58+12*{IN["asm"]}*0.0164', 'A', 'JLCPCB の料金表(作業 3.58 + 1か所 0.0164)'); cost('2 部品を載せる', '1枚ごとの追加、梱包、向きの確認', A_, 1.43, 'A', '0.48 + 0.50 + 0.45。まとめて1枚ごとに計算した、高めの見方')
for k, t in (('A', '値段を確かめた部品'), ('B', '値段が目安の部品')): cost('3 基板の部品', f'{t}', 1, f'=SUMIF(部品!K{b0}:K{b1},"{k}",部品!I{b0}:I{b1})', k, '「部品」のシートの合計')
cost('3 基板の部品', '取り寄せの手数料と送料', 1, 40, 'C', 'CPU、無線、充電器の見分けの3種類は JLCPCB に在庫が見つからない、または少ない。取り寄せの条件は未確認')
cost('4 画面・電池・音', '7インチ画面', U_, 18.33, 'A', 'ER-TFT070A2-6 の1個の値段'); cost('4 画面・電池・音', '静電容量タッチの追加', U_, 7.69, 'A', '同じページの追加の値段。型番 ER-TPC070-6 と同じ物かを注文の前に確認する'); cost('4 画面・電池・音', '画面の送料', 1, 25, 'C', 'ページに金額の表示なし')
cost('4 画面・電池・音', 'スピーカー AS02508MS', U_, 3.39, 'B', '1個の値段(メキシコのページのドル表示)'); cost('4 画面・電池・音', '電池 4000mAh(保護回路と温度センサー付き)', U_, None, 'C', '型番が決まっていないので推測。目安にした品は 16.90豪ドルだが、国内で PSE の扱いがはっきりした物と、プラグの付け替えの分を足した', yen=4000, abroad=False)
cost('5 ケース', '燃えにくい PETG(UL94 V-0)1kg', 1, 69.99, 'B', '米国の店の通常の値段。使うのは約93g。送料は別'); cost('5 ケース', '印刷', U_, None, 'C', '3Dプリンターを借りる前提で0円。業者に頼むときは別に見積もりが要る', yen=0, abroad=False)
cost('5 ケース', 'ねじ、テープ、スポンジ', 1, None, 'C', 'M2×5、M2.5×5、M2.5×6、M2.5×12、両面テープなど', yen=2500, abroad=False)
cost('6 そのほか', 'microSD カード', U_, None, 'C', '32GB くらいのもの', yen=1500, abroad=False); cost('6 そのほか', '国内の送料', 1, None, 'C', '電池、ねじなど数回分', yen=2000, abroad=False)
c1 = C.r; ab = lambda q: '+'.join(f'{q}{r}' for r in ABROAD)
t1 = C.row(['小計', None, None, None, f'=SUM(E{c0}:E{c1})', None, f'=SUM(G{c0}:G{c1})', f'=SUM(H{c0}:H{c1})'], ['total', 'total', 'total', 'total', 'totalyen', 'total', 'totalyen', 'totalyen'])
t2 = C.row(['消費税', '海外から買う物の全部にかけた分', None, None, f'=({ab("E")})*{IN["tax"]}', None, f'=({ab("G")})*{IN["tax"]}', f'=({ab("H")})*{IN["tax"]}', '「条件」のシートを参照'], ['text', 'text', 'text', 'text', 'yen', 'center', 'yen', 'yen', 'note'])
t3 = C.row(['予備費', None, None, None, f'=(E{t1}+E{t2})*{IN["cont"]}', None, f'=(G{t1}+G{t2})*{IN["cont"]}', f'=(H{t1}+H{t2})*{IN["cont"]}', '「条件」のシートを参照'], ['text', 'text', 'text', 'text', 'yen', 'center', 'yen', 'yen', 'note'])
t4 = C.row(['合計', None, None, None, *[f'={q}{t1}+{q}{t2}+{q}{t3}' if q else None for q in ('E', '', 'G', 'H')]], ['total', 'total', 'total', 'total', 'totalyen', 'total', 'totalyen', 'totalyen'])

M = Sheet('まとめ', [40, 16, 16, 16, 60]); M.row(['NEMOTO ONE 見積もり(試作1回目)'], 'title'); M.row([f'{DAY} に調べた値段。注文はしていません。業者の正式な見積もりではありません。'], 'note')
M.row(['費用(円)', '低め', '見込み', '高め', '説明'], 'head'); m0 = M.r + 1; KIND = ['1 基板', '2 部品を載せる', '3 基板の部品', '4 画面・電池・音', '5 ケース', '6 そのほか']
WHAT = ['基板5枚と送料', '2枚に載せる(1枚は予備)', '2枚分', '1台分。電池は型番が未定', '材料は1kg単位。印刷は借りる前提', 'microSD と国内の送料']
for k, w in zip(KIND, WHAT):
    r = M.r + 1; M.row([k, *[f'=SUMIF(費用!A{c0}:A{c1},A{r},費用!{q}{c0}:{q}{c1})' for q in 'GEH'], w], ['text', 'yen', 'yen', 'yen', 'note'])
M.row(['消費税', *[f'=費用!{q}{t2}' for q in 'GEH'], '海外から買う物の10%'], ['text', 'yen', 'yen', 'yen', 'note']); M.row(['予備費', *[f'=費用!{q}{t3}' for q in 'GEH'], '20%'], ['text', 'yen', 'yen', 'yen', 'note']); m1 = M.r
mt = M.row(['合計', *[f'=SUM({q}{m0}:{q}{m1})' for q in 'BCD']], ['total', 'totalyen', 'totalyen', 'totalyen', 'total']); M.row(['「費用」の合計との差(0ならよい)', *[f'=ROUND({a}{mt}-費用!{q}{t4},0)' for a, q in zip('BCD', 'GEH')]], ['note', 'yen', 'yen', 'yen']); M.row([])
M.row(['見込みの内訳(税と予備費の前)', None, '円', '割合', '確かさ'], 'head'); q0 = M.r + 1
for k, w in (('A', 'その日にページで見た値段'), ('B', '似た品、別の数量、別の国の店の値段'), ('C', '自分の推測')):
    r = M.r + 1; M.row([k, None, f'=SUMIF(費用!F{c0}:F{c1},A{r},費用!E{c0}:E{c1})', f'=C{r}/費用!E{t1}', w], ['center', 'text', 'yen', 'pct', 'note'])
M.row([]); M.row(['この見積もりに入っていないもの'], 'head')
for t in ('詳しい第三者に設計を見てもらう費用(電池を含むので、注文の前に必要。相手に見積もりを頼む)', '作り直しの費用。1回目で動かないことは珍しくない。基板・実装・部品がもう1回分かかる', 'テスター、はんだごて、USB-C の充電器(5V 1.5A 以上)などの道具', '3Dプリントを業者に頼むときの費用', '売る場合に必要な手続き(電池や無線の決まり、名前の調査)'): M.row(['・' + t], 'note')

S = Sheet('出典', [70, 100]); S.row(['値段を見た所'], 'title'); S.row(['内容', '場所'], 'head')
for a, u in SRC.values(): S.row([a, u], ['text', 'note'])
BOOK = [M, C, B, J, S]

# ───── 式の計算(表示用の値を入れるため。表計算ソフトで開くと計算し直される)─────
memo = {}
def value(s, r, c):
    k = (s.name, r, c)
    if k not in memo:
        v = s.cells.get((r, c), (None,))[0]; memo[k] = calc(s, v[1:]) if isinstance(v, str) and v.startswith('=') else v
    return memo[k]
def calc(s, f):
    book = {x.name: x for x in BOOK}; keep = []
    f = re.sub(r'"[^"]*"', lambda m: (keep.append(m[0]), f'§{len(keep) - 1}§')[1], f)
    def ref(m):
        sh = f'book[{m[1][:-1]!r}]' if m[1] else 's'; a = m[2].replace('$', ''); z = (m[3] or '').replace('$', '')
        p = lambda q: (int(q[1:]), ord(q[0]) - 65)
        return f'rng({sh},{p(a)},{p(z[1:])})' if z else f'num(value({sh},{p(a)[0]},{p(a)[1]}))'
    f = re.sub(r'([^\W\d]+!)?(\$?[A-Z]\$?\d+)(:\$?[A-Z]\$?\d+)?', ref, f)
    f = re.sub(r'§(\d+)§', lambda m: keep[int(m[1])], f)
    num = lambda v: 0 if v is None else v
    rng = lambda sh, a, z: [value(sh, r, c) for r in range(a[0], z[0] + 1) for c in range(a[1], z[1] + 1)]
    flat = lambda a: [v for x in a for v in (x if isinstance(x, list) else [x]) if isinstance(v, (int, float))]
    env = dict(book=book, s=s, value=value, num=num, rng=rng, SUM=lambda *a: sum(flat(a)), ROUND=round, MAX=lambda *a: max(flat(a)), IF=lambda c, a, b: a if c else b, ROUNDUP=lambda v, d: math.ceil(round(v * 10 ** d, 9)) / 10 ** d,
               COUNTA=lambda a: sum(v is not None for v in a), SUMIF=lambda a, k, b: sum(y or 0 for x, y in zip(a, b) if x == k))
    return eval(f, env)

# ───── xlsx を書く ─────
FONT = ['<font><sz val="10"/><name val="Arial"/></font>', '<font><b/><sz val="15"/><name val="Arial"/></font>', '<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Arial"/></font>', '<font><b/><sz val="10"/><name val="Arial"/></font>', '<font><sz val="10"/><color rgb="FF0000FF"/><name val="Arial"/></font>', '<font><sz val="9"/><color rgb="FF555555"/><name val="Arial"/></font>']
FILL = ['<fill><patternFill patternType="none"/></fill>', '<fill><patternFill patternType="gray125"/></fill>'] + [f'<fill><patternFill patternType="solid"><fgColor rgb="FF{c}"/></patternFill></fill>' for c in ('1F3B57', 'FFFF99', 'E3EAF1')]
FMT = {164: '"¥"#,##0;("¥"#,##0);"-"', 165: '"$"#,##0.00', 166: '"$"#,##0.0000', 167: '#,##0', 168: '0%', 169: '#,##0.0##'}
XF = dict(text=(0, 0, 0, 'l'), title=(1, 0, 0, 'n'), head=(2, 2, 0, 'c'), yen=(0, 0, 164, 'r'), usd=(0, 0, 165, 'r'), usd4=(0, 0, 166, 'r'), int=(0, 0, 167, 'r'), inyen=(4, 3, 164, 'r'), innum=(4, 3, 169, 'r'), inpct=(4, 3, 168, 'r'), inusd=(4, 0, 166, 'r'),
          total=(3, 4, 167, 'l'), totalyen=(3, 4, 164, 'r'), note=(5, 0, 0, 'l'), center=(0, 0, 0, 'c'), pct=(0, 0, 168, 'r'), link=(0, 0, 0, 'l'), linkusd=(0, 0, 165, 'r'), warn=(3, 0, 0, 'l'))
AL = dict(l='<alignment vertical="top" wrapText="1"/>', n='<alignment vertical="center"/>', c='<alignment horizontal="center" vertical="top" wrapText="1"/>', r='<alignment horizontal="right" vertical="top"/>')
line = '<border><left/><right/><top/><bottom style="thin"><color rgb="FFD0D5DB"/></bottom><diagonal/></border>'
styles = ('<?xml version="1.0" encoding="UTF-8"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">' + f'<numFmts count="{len(FMT)}">' + ''.join(f'<numFmt numFmtId="{k}" formatCode="{escape(v, {chr(34): "&quot;"})}"/>' for k, v in FMT.items()) + '</numFmts>'
          + f'<fonts count="{len(FONT)}">{"".join(FONT)}</fonts><fills count="{len(FILL)}">{"".join(FILL)}</fills><borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border>{line}</borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="{len(STY)}">'
          + ''.join('<xf numFmtId="{2}" fontId="{0}" fillId="{1}" borderId="{b}" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">{al}</xf>'.format(*XF[s][:3], b=0 if s in ('title', 'note') else 1, al=AL[XF[s][3]]) for s in STY) + '</cellXfs></styleSheet>')
def sheet_xml(s, first):
    o = []
    for r in range(1, s.r + 1):
        cs = []
        for c in range(len(s.widths)):
            if (r, c) not in s.cells: continue
            v, st = s.cells[r, c]; a = f'r="{col(c)}{r}" s="{STY.index(st)}"'
            if isinstance(v, str) and v.startswith('='):
                q = value(s, r, c); cs.append(f'<c {a}><f>{escape(v[1:])}</f><v>{q!r}</v></c>')
            elif isinstance(v, (int, float)): cs.append(f'<c {a}><v>{v}</v></c>')
            else: cs.append(f'<c {a} t="inlineStr"><is><t xml:space="preserve">{escape(v)}</t></is></c>')
        o.append(f'<row r="{r}">{"".join(cs)}</row>')
    head = next(r for r in range(1, s.r + 1) if s.cells.get((r, 0), (0, 0))[1] == 'head')
    return ('<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>'
            f'<sheetViews><sheetView {"tabSelected=\"1\" " if first else ""}showGridLines="0" workbookViewId="0"><pane ySplit="{head}" topLeftCell="A{head + 1}" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><sheetFormatPr defaultRowHeight="15"/>'
            f'<cols>{"".join(f"<col min=\"{i + 1}\" max=\"{i + 1}\" width=\"{w}\" customWidth=\"1\"/>" for i, w in enumerate(s.widths))}</cols><sheetData>{"".join(o)}</sheetData><pageSetup paperSize="9" orientation="landscape" fitToWidth="1" fitToHeight="0"/></worksheet>')
REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'; PK = 'http://schemas.openxmlformats.org/package/2006'
with zipfile.ZipFile('見積もり.xlsx', 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml', f'<?xml version="1.0" encoding="UTF-8"?><Types xmlns="{PK}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>' + ''.join(f'<Override PartName="/xl/worksheets/sheet{i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(len(BOOK))) + '</Types>')
    z.writestr('_rels/.rels', f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="{PK}/relationships"><Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    z.writestr('xl/workbook.xml', f'<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="{REL}"><sheets>' + ''.join(f'<sheet name="{s.name}" sheetId="{i + 1}" r:id="rId{i + 1}"/>' for i, s in enumerate(BOOK)) + '</sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>')
    z.writestr('xl/_rels/workbook.xml.rels', f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="{PK}/relationships">' + ''.join(f'<Relationship Id="rId{i + 1}" Type="{REL}/worksheet" Target="worksheets/sheet{i + 1}.xml"/>' for i in range(len(BOOK))) + f'<Relationship Id="rId99" Type="{REL}/styles" Target="styles.xml"/></Relationships>')
    z.writestr('xl/styles.xml', styles)
    for i, s in enumerate(BOOK): z.writestr(f'xl/worksheets/sheet{i + 1}.xml', sheet_xml(s, i == 0))

# ───── 実装用の部品表と、読むための見積もり.md ─────
import os
os.makedirs('製造データ', exist_ok=True)
with open('製造データ/実装用部品表_BOM.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['Comment', 'Designator', 'Footprint', 'MPN (candidate, not verified)', 'LCSC Part #', 'Quantity', 'Note'])
    for refs_, vals, form, n, (mpn, lcsc, usd, stock, rank, note) in bom: w.writerow([' / '.join(vals), ','.join(r for g in refs_ for r in spread(g)), form, mpn, lcsc, n, note])
Y = lambda v: f'¥{round(v, -2):,.0f}'; g = lambda s, r, c: value(s, r, c)
md = [f'# NEMOTO ONE 見積もり(試作1回目)', '', f'**見込みは約 {round(g(M, mt, 2) / 1e4)}万円、幅は約 {round(g(M, mt, 1) / 1e4)}万〜{round(g(M, mt, 3) / 1e4)}万円です。** 基板5枚を作り、2枚に部品を載せ、1台を完成させる場合です。', '',
      f'値段は {DAY} に調べました(1ドル {J.cells[3, 1][0]}円)。注文はしていません。業者の正式な見積もりではありません。式の入った表は [見積もり.xlsx](見積もり.xlsx) にあり、枚数や円の値を変えると計算し直せます。', '',
      '## 費用のまとめ', '', '| 費用 | 低め | 見込み | 高め | 説明 |', '|---|---:|---:|---:|---|']
for r in range(m0, m1 + 1): md.append(f'| {g(M, r, 0)} | {Y(g(M, r, 1))} | {Y(g(M, r, 2))} | {Y(g(M, r, 3))} | {g(M, r, 4)} |')
md += [f'| **合計** | **{Y(g(M, mt, 1))}** | **{Y(g(M, mt, 2))}** | **{Y(g(M, mt, 3))}** | |', '', '100円単位に丸めているので、足した値と合計が少し違うことがあります。', '', '## 値段の確かさ', '', '| 確かさ | 意味 | 見込みに占める割合(税と予備費の前) |', '|---|---|---:|']
for r in range(q0, q0 + 3): md.append(f'| {g(M, r, 0)} | {g(M, r, 4)} | {g(M, r, 3):.0%} |')
md += ['', '低めと高めの幅、予備費の20%は、私(Claude)が決めた値です。', '', '## 入っていないもの', '', *[f'- {M.cells[r, 0][0][1:]}' for r in range(q0 + 5, M.r + 1)], '', '## 内訳', '', '| 区分 | 項目 | 数 | 単価 | 小計 | 確かさ | 根拠 |', '|---|---|---:|---:|---:|:-:|---|']
for r in range(c0, c1 + 1):
    v = [g(C, r, i) for i in range(9)]; md.append(f'| {v[0]} | {v[1]} | {v[2]:,.0f} | {"" if v[3] is None else f"${v[3]:,.4f}" if v[3] < .01 else f"${v[3]:,.2f}"} | {Y(v[4])} | {v[5]} | {v[8]} |')
warn = [e for e in bom if e[4][3] is None or e[4][3] < 1000 or e[4][4] != 'A']
md += ['', '## 手に入りにくいかもしれない部品', '', '| 部品 | 見つかった在庫 | 気をつけること |', '|---|---:|---|', *[f'| {e[4][0]} | {"未確認" if e[4][3] is None else f"{e[4][3]:,}"} | {e[4][5] or "在庫が1,000個より少ない"} |' for e in warn], '',
       f'部品全部({total}個、{len(bom)}種類)の候補の型番と値段は、xlsx の「部品」のシートにあります。**型番は候補で、資料との照合はまだです。**', '', '## 値段を見た所', '', *[f'- [{a}]({u})' for a, u in SRC.values()], '', 'この文書は `tools/estimate.py` で作っています。']
open('見積もり.md', 'w', encoding='utf-8').write('\n'.join(md) + '\n')
print('部品', total, '個', len(bom), '種類 / X線', xray, '/ 部品の合計 $%.2f' % value(B, b1 + 1, 8)); print('合計', [round(g(M, mt, i)) for i in (1, 2, 3)], '差', [round(g(M, mt + 1, i), 6) for i in (1, 2, 3)])
assert len(refs) == len(set(refs)) == total, '記号の数が合わない'; assert XRAY <= set(refs), XRAY - set(refs)
