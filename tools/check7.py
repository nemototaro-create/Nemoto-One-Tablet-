import pcbnew as p, math, itertools, re, sys, os
sys.path.insert(0,'tools'); import kigen as k, genlib
b=p.LoadBoard(sys.argv[1]); F={f.GetReference():f for f in b.GetFootprints()}; mm=lambda v:p.ToMM(v)-50
bb=lambda q:[mm(v) for v in (q.GetLeft(),q.GetTop(),q.GetRight(),q.GetBottom())]; P1=lambda q:(mm(q.GetPosition().x),mm(q.GetPosition().y))
# 1 アンテナ
m=F['U501']; ox=mm(m.GetPosition().x)-7.75; oy=mm(m.GetPosition().y)-10.5
R=[(ox+5.72,oy,ox+13.62,oy+6.5,'指定'),(ox-3.9,oy,ox+19.4,oy+5.35,'余裕')]; bad=[]; n=0
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for l in z.GetLayerSet().Seq():
        fp=z.GetFilledPolysList(l)
        for x1,y1,x2,y2,w in R:
            for i in range(25):
                for j in range(25):
                    n+=1
                    if fp.Contains(p.VECTOR2I(p.FromMM(50+x1+(x2-x1)*(i+.5)/25),p.FromMM(50+y1+(y2-y1)*(j+.5)/25))): bad.append((w,b.GetLayerName(l)))
print('1 アンテナ: 銅箔の点検',n,'点 入り込み',len(bad),'/ 範囲内の部品',[r for r,f in F.items() if r not in('U501','LCD1','BT1') for q in f.Pads() for c in [bb(q.GetBoundingBox())] for r_ in R if c[0]<r_[2] and c[2]>r_[0] and c[1]<r_[3] and c[3]>r_[1]] or 'なし')
L=[bb(g.GetBoundingBox()) for g in F['LCD1'].GraphicalItems() if g.GetClass()=='PCB_SHAPE']; o=max(L,key=lambda c:c[2]-c[0]); a=min(L,key=lambda c:c[2]-c[0]); B=[bb(g.GetBoundingBox()) for g in F['BT1'].GraphicalItems() if g.GetClass()=='PCB_SHAPE'][0]
print('  画面の外形',[round(v,2) for v in o],' 表示部',[round(v,2) for v in a],' 電池',[round(v,1) for v in B]); print('  アンテナの下端 y=%.2f、画面の金属の上端 y=%.2f、電池まで %.1fmm'%(oy+6.5,o[1],B[0]-(ox+13.62)))
# 2 ケーブル: 図面の端子の位置(見る人の左の縁からの距離)と、端子の位置・差し口の向き
for r,n1,x1,n2,x2,LEN,zz in (('J901','1',69.7,'50',69.7+24.5,45.72,2.6),('J902','1',151.25,'10',151.25+4.5,71.3,4.6)):
    q={u.GetNumber():P1(u) for u in F[r].Pads()}; e=[round(q[n1][0]-(o[2]-x1),2),round(q[n2][0]-(o[2]-x2),2)]
    bend=math.pi*(zz-1.0+3.0-0)/2; reach=o[3]-(LEN-bend); tip=mm(F[r].GetPosition().y)
    print(f'2 {r}: 横のずれ {e} mm、差し口は', '下(ケーブル側)' if q['MP'][1]>q[n1][1] else '上(逆)', f'、先端が届く位置 y={reach:.1f}、端子の中 y={tip:.1f}(余り {tip-reach:.1f}mm)')
# 3 高さ
S='/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels'
def zr(path):
    t=open(path,errors='replace').read(); zs=[]; N_='([-+0-9.eE]+)'
    for q in re.finditer(r'Transform \{ translation %s %s %s.*?geometry (?:Box \{ size %s %s %s|Cylinder \{[^}]*height %s)'%((N_,)*7),t): z=float(q[3]); h=float(q[6] or q[7]); zs+=[z-h/2,z+h/2]
    for q in re.finditer(r'point\s*\[(.*?)\]',t,re.S): zs+=[float(x.split()[2]) for x in q[1].split(',') if len(x.split())==3]
    return max(zs)*2.54 if zs else None
H={}; no=[]; cache={}
for r,f in F.items():
    for q in f.Models():
        w=re.sub(r'\.(step|stp)$','.wrl',re.sub(r'\$\{KICAD\d_3DMODEL_DIR\}',S,q.m_Filename).replace('${KIPRJMOD}',__import__('os').getcwd()))
        if w not in cache: cache[w]=zr(w) if os.path.exists(w) else None
        if cache[w] is None: no.append(r)
        else: H[r]=cache[w]
front=sorted(((H[r],r) for r in H if not F[r].IsFlipped() and r!='BT1'),reverse=True)[:5]; back=sorted(((H[r],r) for r in H if F[r].IsFlipped() and r!='LCD1'),reverse=True)[:5]
print('3 高さ 表',[(round(h,2),r) for h,r in front],' 裏',[(round(h,2),r) for h,r in back],' 3Dの形がない',no or 'なし'); print('  合計の厚み %.2f mm(部品 %.2f + 基板 1.6 + すき間 3.0 + 画面 5.1)、電池の上面 %.2f'%(front[0][0]+1.6+3+5.1,front[0][0],H['BT1']))
u=[(round(H.get(r,0),2),r) for r,f in F.items() if f.IsFlipped() and r not in('LCD1','J901','J902') for c in [bb(f.GetBoundingBox(False))] for X1,X2,Y1 in ((69.9,96.0,75),(8.9,14.4,52)) if c[2]>X1 and c[0]<X2 and c[3]>Y1]; print('  ケーブルの真下の部品',u or 'なし')
# 4 資料のピン表との照合
net=k.parse(open(sys.argv[2]).read()); g=lambda c,key: next((str(x[1]) for x in c if isinstance(x,list) and x[0]==key),''); N={}
for q in next(x for x in net if isinstance(x,list) and x[0]=='nets')[1:]:
    for x in q:
        if isinstance(x,list) and x[0]=='node': N[(g(x,'ref'),g(x,'pin'))]=g(q,'name').split('/')[-1]
def T(r,s): return {(r,a.split(':')[0]):a.split(':')[1] for a in s.split()}
w={}
w|=T('J901','1:BL_A 2:BL_A 3:BL_K 4:BL_K 5:GND 6:LCD_VCOM 7:3V3 8:TFT_MODE 9:TFT_DE 10:TFT_VS 11:TFT_HS '+' '.join(f'{12+i}:TFT_B{7-i} {20+i}:TFT_G{7-i} {28+i}:TFT_R{7-i}' for i in range(8))+' 36:GND 37:TFT_CLK 38:GND 39:TFT_LR 40:TFT_UD 41:LCD_VGH 42:LCD_VGL 43:LCD_AVDD 44:LCD_RSTN 46:LCD_VCOM 47:TFT_DITHB 48:GND')
w|=T('J902','1:GND 2:TOUCH_SDA 3:TOUCH_SCL 4:TOUCH_RSTN 5:TOUCH_INTN 7:3V3 8:3V3 9:GND 10:GND')
w|=T('U1001','24:VBUS_CHG 1:VBUS_CHG 23:CHG_PMID 9:GND 6:GND 8:CHG_ILIM 10:CHG_ICHG 11:CHG_TS 19:CHG_SW 20:CHG_SW 21:CHG_BTST 22:CHG_REGN 15:VSYS 16:VSYS 13:VBAT 14:VBAT 5:CHG_STAT 7:CHG_PGN 17:GND 18:GND 25:GND')
w|=T('U1002','1:CC1 2:CC2 3:GND 4:VBUS_DET 7:CC_OUT1 10:GND 11:GND 12:VSYS')|T('U1003','2:CC_OUT1 3:GND 4:ILIM_15 5:VSYS')|T('U1004','1:TOUCH_SDA 2:TOUCH_SCL 3:GND 5:GAUGE_VDD 6:BAT_P 7:VBAT 8:BAT_P 10:GAUGE_BIN 12:GAUGE_INTN 13:GND')
w|=T('U1101','1:VSYS 2:GND 3:LCD_EN 4:LCD_CT 5:LCD_QOD 6:LCD_VIN')|T('U1102','1:LCD_COMP 3:LCD_FDLY 4:LCD_FB 5:LCD_DLY1 6:LCD_DLY2 7:LCD_VIN 8:LCD_SW 9:LCD_SW 10:GND 11:GND 12:LCD_AVDD 13:LCD_VCOM 14:LCD_VCIN 15:LCD_FBP 16:LCD_VIN 17:LCD_ADJ 18:LCD_VGH 19:LCD_CPI 20:LCD_DRVP 21:LCD_DRVN 22:GND 23:LCD_REF 24:LCD_FBN 25:GND')
w|=T('U901','1:VSYS 2:TFT_BL 3:BL_SW 4:GND 5:BL_COMP 6:BL_K')|T('J1001','1:BAT_CONN 2:CHG_TS 3:GND')|T('J101','A5:CC1 B5:CC2 A6:OTG_DP A7:OTG_DM')|T('U501','5:VSYS 20:VDD 12:WL_REG_ON 19:WL_32K 29:WL_SCK')|T('U601','2:VSYS 7:VSYS 8:VSYS')|T('U701','2:+5V 3:+5V 4:+5V 5:+5V 14:USBH_VBUS')
w|=T('U101','36:VSYS 8:VSYS 12:VSYS 28:VSYS 24:VSYS 34:+5V 37:+5V 7:LX1 11:LX2 29:LX3 25:LX4 33:LX_BST')
w|=T('D1102','1:LCD_VGL 2:GND 3:LCD_CN')|T('D1103','1:LCD_AVDD 2:LCD_CPI 3:LCD_CP')
e=[(a_,v,N.get(a_)) for a_,v in w.items() if N.get(a_)!=v]; print('4 資料のピン表との照合',len(w),'本 違い',e or 'なし')
print('  電池の + の印', '+' , [(t.GetText(),P1(t)) for t in b.GetDrawings() if t.GetClass()=='PCB_TEXT' and t.GetText() in '+-' and P1(t)[0]>85], ' 1番(+)',[tuple(round(v,1) for v in P1(q)) for q in F['J1001'].Pads() if q.GetNumber()=='1'],' 3番(−)',[tuple(round(v,1) for v in P1(q)) for q in F['J1001'].Pads() if q.GetNumber()=='3'])
irq={}; [irq.setdefault(int(u[2:]),[]).append(v) for u,v in genlib.GPIO.items() if v in('TOUCH_INTN','PMIC_INTN','WL_HOST_WAKE','BT_HOST_WAKE','SD_CD','USBH_FAULTN','CHG_PGN','GAUGE_INTN')]; print('  割り込みの番号の重なり',[v for v in irq.values() if len(v)>1] or 'なし')
# 5 CPU と画面の線
def P(r):
    d={}
    for q in F[r].Pads(): d.setdefault(q.GetNetname().split('/')[-1],[]).append(P1(q))
    return d
D=lambda c,d: max(0,1)
A=P('U1'); C={}
for i in range(1,8): C|=P(f'RN90{i}')
o_=lambda a,b_,c:(b_[0]-a[0])*(c[1]-a[1])-(b_[1]-a[1])*(c[0]-a[0]); Ls=[(A[n][0],C[n][0]) for n in A if n.startswith('LCD_') and n in C]
print('5 画面の信号',len(Ls),'本 交差',sum(1 for (a1,b1),(c1,d1) in itertools.combinations(Ls,2) if o_(a1,b1,c1)*o_(a1,b1,d1)<0 and o_(c1,d1,a1)*o_(c1,d1,b1)<0),'最長 %.0fmm'%max(math.dist(*l) for l in Ls))
for r,refs in (('U1001',('C1002','C1003','L1001','C1005','C1006','C1007','C1001','C1004')),('U1102',('L1101','D1101','C1103','C1107','C1109','C1119'))): print('  ',r,'との中心の距離',{x:round(math.dist(P1(F[r]),P1(F[x])),1) for x in refs})
