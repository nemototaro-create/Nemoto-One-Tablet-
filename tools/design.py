"""NEMOTO ONE(7インチのLinux端末)の回路。実行すると回路図一式を書き出す。
出典: AN5031 Rev5 (CPU・電源・Ethernet・SD・USB), AN5122 Rev3 (DDR3L), DS12792 Rev10 (STPMIC1),
      Ezurio Sterling-LWB+ v2.3, Maxim 19-6779 Rev7 (MAX98357A), TI SLVSCR1C (TPS25810),
      TI SLUSCK6C (BQ25606), TI SLUSBH1C (BQ27441), TI SLLSEN9F (TUSB320), TI SLVS576B (TPS65150), EastRising ER-TFT070A2-6"""
import json, os, sys
import kigen as k, genlib
from kigen import Project, Sheet

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
genlib.write(OUT + '/lib/linuxpc.kicad_sym'); k.LOCAL = OUT + '/lib/linuxpc.kicad_sym'
MAP = json.load(open(OUT + '/tools/swap.json')) if os.path.exists(OUT + '/tools/swap.json') else {}
C = lambda size: {'0402': 'Capacitor_SMD:C_0402_1005Metric', '0603': 'Capacitor_SMD:C_0603_1608Metric', '0805': 'Capacitor_SMD:C_0805_2012Metric', '1206': 'Capacitor_SMD:C_1206_3216Metric', '1210': 'Capacitor_SMD:C_1210_3225Metric'}[size]
u1, u4, u10, u22, n100 = ('1u', C('0402')), ('4.7u', C('0402')), ('10u', C('0603')), ('22u', C('0603')), '100n'
u1_25, n330 = ('1u 25V', C('0603')), ('330n 50V', C('0603'))
tft = ['DE', 'VS', 'HS'] + [f'{c}{i}' for c in 'BGR' for i in range(7, -1, -1)] + ['CLK']   # 画面の端子 9〜35, 37 番の順
MPU = 'linuxpc:STM32MP157DAA1'
P = Project('linux-pc', ['VBUS_IN', 'VSYS', '+5V', '3V3', 'VDD', 'VDDCORE', 'VDD_DDR', 'VDD_SD', 'VDDA', 'VDD_USB', 'VREF_DDR'])
FP_USBC = 'Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal'
FP_SW = 'Button_Switch_SMD:SW_SPST_TL3342'
usbc = lambda vbus, dp, dm, cc1, cc2: {'VBUS': vbus, 'GND': 'GND', 'CC1': cc1, 'CC2': cc2, 'D+': dp, 'D-': dm, 'SBU1': 'NC', 'SBU2': 'NC', 'SHIELD': 'GND'}

# ───────── 1. 電源 ─────────
s = Sheet(P, 1, 'power.kicad_sch', '1 電源', '"User" 420 330')
s.box(13, 14, 128, 112, 'USB Type-C(充電と書き込み)')
s.ic('Connector:USB_C_Receptacle_USB2.0_16P', 'J', 'USB-C 充電+書込', 35, 55, usbc('VBUS_IN', 'OTG_DP', 'OTG_DM', 'CC1', 'CC2'), fp=FP_USBC, rp=(27, 32), vp=(35, 34.5), fields={'MPN': 'USB4105-GF-A'})
s.rows(95, 32, [('F', '3A', 'VBUS_IN', 'VBUS_CHG'), ('TVS', 'SMF5.0A', 'VBUS_CHG', 'GND')], 10.16)
s.ic('Power_Protection:USBLC6-2SC6', 'D', 'USBLC6-2SC6', 95, 78, {'1': 'OTG_DM', '6': 'OTG_DM', '3': 'OTG_DP', '4': 'OTG_DP', '5': 'VBUS_IN', '2': 'GND'}, rp=(104, 71), vp=(107, 88))
s.text(14, 96, 'TVS は 5V 系の突入・静電気対策。ヒューズの後ろに置き、異常な電圧が続いたときはヒューズが切れるようにする。CC1 と CC2 は「10 充電と電池」の TUSB320 につながる。\nデータ線は CPU の USB OTG につながり、PC からの書き込みに使う。', 1.4)
s.box(134, 14, 285, 190, '電源管理IC STPMIC1A(AN5031 図31 の構成)')
s.ic('linuxpc:STPMIC1A', 'U', 'STPMIC1A', 210, 92, {
    'VIN': 'VSYS', 'BUCK1IN': 'VSYS', 'BUCK2IN': 'VSYS', 'BUCK3IN': 'VSYS', 'BUCK4IN': 'VSYS', 'LDO16IN': '3V3', 'LDO25IN': '3V3', 'LDO3IN': 'VDD_DDR', 'VIO': 'VDD',
    'VLXBST': 'LX_BST', 'SWIN': '+5V', 'PONKEYn': 'PWR_KEY', 'WAKEUP': 'NC', 'PWRCTRL': 'PWR_ON', 'RSTn': 'NRST', 'INTn': 'PMIC_INTN', 'SDA': 'PMIC_SDA', 'SCL': 'PMIC_SCL',
    'INTLDO': 'INTLDO', 'AGND': 'GND', 'GNDLDO': 'GND', 'VLX1': 'LX1', 'VOUT1': 'VDDCORE', 'VLX2': 'LX2', 'VOUT2': 'VDD_DDR', 'VLX3': 'LX3', 'VOUT3': 'VDD', 'VLX4': 'LX4', 'VOUT4': '3V3',
    'LDO1OUT': 'VDDA', 'LDO2OUT': 'NC', 'LDO3OUT': 'NC', 'LDO4OUT': 'VDD_USB', 'LDO5OUT': 'VDD_SD', 'LDO6OUT': 'NC', 'VREFDDR': 'VREF_DDR', 'BSTOUT': '+5V', 'VBUSOTG': 'NC', 'SWOUT': 'NC',
    'PGND1': 'GND', 'PGND2': 'GND', 'PGND3': 'GND', 'PGND4': 'GND', 'PGND5': 'GND', 'EPGND': 'GND'}, rp=(210, 46), vp=(210, 48.5), fields={'MPN': 'STPMIC1APQR'})
s.text(138, 146, '起動順(IC内部で固定): VDD 3.3V → VDDCORE 1.2V と 3V3 と VDD_SD 2.9V → VDD_USB 3.3V\nVDD_DDR 1.35V と VDDA は、起動プログラムが後から入れる。\nDDR3L が1個なので終端電源(LDO3OUT)は使わない。\n入力 VSYS は充電ICの出力(3.5〜4.4V)。電池が減って約3.3V になると、このICが自動で止まる。\n+5V は電池から作る 5.2V。USB 機器を使うときに Linux が入れる(最大 1.1A)。', 1.4)
s.box(291, 14, 407, 80, '降圧コイル(DFE252012P-1R0M 相当)')
s.rows(345, 28, [('L', '1uH', 'LX1', 'VDDCORE'), ('L', '1uH', 'LX2', 'VDD_DDR'), ('L', '1uH', 'LX3', 'VDD'), ('L', '1uH', 'LX4', '3V3'), ('L', '1uH', 'VSYS', 'LX_BST')], 7.62)
s.box(291, 86, 407, 190, 'ボタン・リセット・電源ランプ')
for y, ref, val, net in ((102, 'SW101', '電源', 'PWR_KEY'), (116, 'SW102', 'リセット', 'NRST')):
    s.ic('Switch:SW_Push', 'SW', val, 345, y, {'1': net, '2': 'GND'}, ref=ref, fp=FP_SW, rp=(345, y - 5), vp=(345, y + 3))
s.rows(345, 130, [('C', '10n', 'NRST', 'GND'), ('R', '1.5k', 'VDD', 'PMIC_SDA'), ('R', '1.5k', 'VDD', 'PMIC_SCL'), ('R', '1k', '3V3', 'LED_PWR'), ('LED', '緑 電源', 'GND', 'LED_PWR')], 8.89)
s.box(13, 196, 407, 288, 'コンデンサ(DS12792 表2)と電源の印')
s.bank(20, 217, 'VSYS', [('4.7u', C('0402')), u10, u10, u10, u10, u10])
s.bank(85, 217, 'VDDCORE', [u22, u22]); s.bank(112, 217, 'VDD_DDR', [u22, u10]); s.bank(139, 217, 'VDD', [u22]); s.bank(158, 217, '3V3', [u22, u22, u1, u1])
s.bank(200, 217, 'VDDA', [u4]); s.bank(219, 217, 'VDD_USB', [u4]); s.bank(238, 217, 'VDD_SD', [u4]); s.bank(257, 217, 'VREF_DDR', [u1]); s.bank(276, 217, 'INTLDO', [u4]); s.bank(295, 217, '+5V', [u22])
for i, n in enumerate(['VBUS_IN', 'VBUS_CHG', 'VDDCORE', 'VDD_DDR', 'VDD', '3V3', 'GND']): s.flag(n, 24 + i * 24, 255)
for i in range(5): s.ic('Mechanical:MountingHole_Pad', 'H', 'M3', 250 + i * 16, 252, {'1': 'GND'}, ref=f'H{i+1}', fp='MountingHole:MountingHole_3.2mm_M3_Pad_Via', rp=(250 + i * 16, 246), vp=(254 + i * 16, 250))
for i in range(3): s.sym('Mechanical:Fiducial', f'FID{i+1}', '位置合わせ', 335 + i * 18, 252, fp='Fiducial:Fiducial_1mm_Mask2mm', rp=(335 + i * 18, 247), vp=(335 + i * 18, 257))

# ───────── 2. CPU 電源 ─────────
s = Sheet(P, 2, 'cpu_power.kicad_sch', '2 CPU 電源', '"User" 420 330')
s.box(13, 14, 200, 150, 'STM32MP157DAA1(1/5 電源)')
s.ic(MPU, 'U', 'STM32MP157DAA1', 105, 80, {
    'VDDCORE': 'VDDCORE', 'VDD': 'VDD', 'VBAT': 'VDD', 'VDD_ANA': 'VDD', 'VDD_PLL': 'VDD', 'VDD_PLL2': 'VDD', 'VDD_DSI': 'VDD', 'VDDQ_DDR': 'VDD_DDR', 'VDDA': 'VDDA', 'VREF+': 'VDDA',
    'VDD3V3_USBHS': 'VDD_USB', 'VDD3V3_USBFS': 'VDD_USB', 'BYPASS_REG1V8': 'GND', 'PDR_ON': 'VDD', 'PDR_ON_CORE': 'VDD', 'VDDA1V8_REG': 'V1V8_REG', 'VDDA1V8_DSI': 'V1V8_REG', 'VDDA1V1_REG': 'V1V1_REG',
    'VDD1V2_DSI_REG': 'V1V2_DSI', 'VDD1V2_DSI_PHY': 'V1V2_DSI', 'DDR_VREF': 'VREF_DDR', 'DDR_ZQ': 'DDR_ZQ', 'USB_RREF': 'USB_RREF',
    **{n: 'GND' for n in ('VSS', 'VSSA', 'VREF-', 'VSS_ANA', 'VSS_PLL', 'VSS_PLL2', 'VSS_DSI', 'VSS_USBHS')}}, unit=1, ref='U1', rp=(105, 46), vp=(105, 49), fields={'MPN': 'STM32MP157DAA1'})
s.box(206, 14, 407, 60, '基準抵抗')
s.rows(265, 30, [('R', '240 1%', 'DDR_ZQ', 'GND'), ('R', '3k 1%', 'USB_RREF', 'GND')], 10.16)
s.text(330, 26, 'VDD3V3_USB は 1.8V 内部電源より先に\n入れてはいけない(破損の恐れ)。\nSTPMIC1A の起動順がこれを守る。', 1.4)
s.box(206, 66, 407, 150, '内蔵電源の出力(外部の部品には使わない)')
s.bank(225, 95, 'V1V8_REG', [('2.2u', C('0402')), u1]); s.bank(265, 95, 'V1V1_REG', [('2.2u', C('0402'))]); s.bank(300, 95, 'V1V2_DSI', [('2.2u', C('0402'))]); s.bank(335, 95, 'VREF_DDR', [n100]); s.bank(365, 95, 'VDD_USB', [u1])
s.box(13, 156, 407, 288, 'デカップリング(AN5031 表4 の LFBGA448 の数量)')
s.bank(20, 185, 'VDDCORE', [u1] * 15); s.bank(150, 185, 'VDDCORE', [u10, u10]); s.bank(180, 185, 'VDD_DDR', [u1] * 7 + ['1n', '1n'])
s.bank(270, 185, 'VDD', [u1] * 4 + [n100]); s.bank(320, 185, 'VDD', [u1, u1, u1]); s.bank(355, 185, 'VDDA', [n100, u1, n100, u1])
s.text(268, 198, '左から VDD/VDD_DSI ×4、VBAT', 1.4); s.text(318, 202, 'VDD_ANA、VDD_PLL、VDD_PLL2', 1.4); s.text(353, 198, 'VDDA、VREF+', 1.4)

# ───────── 3. メモリ ─────────
s = Sheet(P, 3, 'ddr3l.kicad_sch', '3 DDR3L メモリ', '"User" 594 310')
AC = [f'A{i}' for i in range(15)] + ['BA0', 'BA1', 'BA2', 'RASN', 'CASN', 'WEN', 'CSN', 'CKE', 'ODT']
order = MAP.get('ac', AC); assert sorted(order) == sorted(AC)
cpu = {f'DDR_{n}': f'DDR_{n}' for n in AC} | {'DDR_A15': 'NC', 'DDR_RESETN': 'DDR_RESETN', 'DDR_CLKP': 'DDR_CK_P', 'DDR_CLKN': 'DDR_CK_N', 'DDR_ATO': 'NC', 'DDR_DTO0': 'NC', 'DDR_DTO1': 'NC'}
for b in range(4):
    on = b < 2
    cpu |= {f'DDR_DQ{i}': f'DDR_DQ{i}' if on else 'NC' for i in range(b * 8, b * 8 + 8)}
    cpu |= {f'DDR_DQM{b}': f'DDR_DQM{b}' if on else 'NC', f'DDR_DQS{b}P': f'DDR_DQS{b}_P' if on else 'NC', f'DDR_DQS{b}N': f'DDR_DQS{b}_N' if on else 'NC'}
s.box(13, 14, 190, 160, 'STM32MP157DAA1(2/5 DDR)'); s.ic(MPU, 'U', 'STM32MP157DAA1', 100, 86, cpu, unit=2, ref='U1', rp=(100, 26), vp=(100, 29))
# 入れ替え可能: バイト内のビット、バイト同士 (AN5122 3.2)
lane = MAP.get('lane', [0, 1]); dq = MAP.get('dq', {str(i): i for i in range(16)})
mem = {f'DQ{i}': f'DDR_DQ{dq[str(i)]}' for i in range(16)}
for nm, b in (('L', lane[0]), ('U', lane[1])): mem |= {f'{nm}DM': f'DDR_DQM{b}', f'{nm}DQS': f'DDR_DQS{b}_P', f'~{{{nm}DQS}}': f'DDR_DQS{b}_N'}
for i in range(16): assert dq[str(i)] // 8 == lane[i // 8]
mem |= {f'A{i}': f'MEM_A{i}' for i in range(15) if i not in (10, 12)} | {'A10/AP': 'MEM_A10', 'A12/~{BC}': 'MEM_A12', 'BA0': 'MEM_BA0', 'BA1': 'MEM_BA1', 'BA2': 'MEM_BA2', '~{RAS}': 'MEM_RASN', '~{CAS}': 'MEM_CASN', '~{WE}': 'MEM_WEN', '~{CS}': 'MEM_CSN',
        'CKE': 'MEM_CKE', 'ODT': 'MEM_ODT', 'CK': 'DDR_CK_P', '~{CK}': 'DDR_CK_N', '~{RESET}': 'DDR_RESETN', 'ZQ': 'MEM_ZQ', 'V_{REFCA}': 'VREF_DDR', 'V_{REFDQ}': 'VREF_DDR', 'V_{DD}': 'VDD_DDR', 'V_{DDQ}': 'VDD_DDR', 'V_{SS}': 'GND', 'V_{SSQ}': 'GND'}
s.box(330, 14, 580, 160, 'MT41K256M16TW-107(4Gbit = 512MB)'); s.ic('Memory_RAM:MT41K256M16TW', 'U', 'MT41K256M16TW-107', 455, 90, mem, rp=(475, 45), vp=(485, 48), fields={'MPN': 'MT41K256M16TW-107:P'})
s.box(196, 14, 324, 258, 'アドレス・制御線の直列抵抗 33Ω(AN5122 3.2)')
for i in range(6): s.pack('33', 260, 38 + i * 36, [f'DDR_{n}' for n in order[i * 4:i * 4 + 4]], [f'MEM_{n}' for n in order[i * 4:i * 4 + 4]])
s.box(330, 166, 580, 258, '終端・基準抵抗')
s.rows(400, 188, [('R', '100 1%', 'DDR_CK_P', 'DDR_CK_N'), ('R', '240 1%', 'MEM_ZQ', 'GND'), ('R', '10k', 'DDR_RESETN', 'GND'), ('R', '10k', 'MEM_CKE', 'GND')], 10.16)
s.text(460, 184, '配線条件(AN5122): 単線 55Ω±10%、差動 100Ω±10%。\n線の間隔は基準面までの高さの3倍以上。\nデータは8本ずつの組の中で自由に入れ替えてよい。\n下位8本と上位8本の組も入れ替えてよい。', 1.6)
s.box(13, 166, 190, 258, 'メモリ側のコンデンサ')
s.bank(20, 195, 'VDD_DDR', [n100] * 9); s.bank(100, 195, 'VDD_DDR', [u1] * 4 + [u10, u10]); s.bank(155, 195, 'VREF_DDR', [n100, n100])
s.bank(20, 230, 'VDD_DDR', [n100] * 6); s.text(75, 226, '← 信号が層を移る場所に置く 100nF(AN5122 5.6)', 1.4)

# ───────── 4. CPU 信号 ─────────
s = Sheet(P, 4, 'cpu_io.kicad_sch', '4 CPU 信号', 'A2')
s.box(13, 14, 200, 130, 'STM32MP157DAA1(3/5 起動・時計・USB・デバッグ)')
s.ic(MPU, 'U', 'STM32MP157DAA1', 105, 70, {'BOOT0': 'BOOT0', 'BOOT1': 'BOOT1', 'BOOT2': 'BOOT2', 'PH0/OSC_IN': 'HSE_IN', 'PH1/OSC_OUT': 'HSE_OUT', 'PC14/OSC32_IN': 'LSE_IN', 'PC15/OSC32_OUT': 'LSE_OUT', 'NRST': 'NRST', 'NRST_CORE': 'NRST_CORE',
    'PWR_ON': 'PWR_ON', 'PWR_LP': 'NC', 'ANA0': 'NC', 'ANA1': 'NC', 'JTMS': 'JTMS', 'JTCK': 'JTCK', 'JTDO': 'JTDO', 'JTDI': 'JTDI', 'NJTRST': 'NC', 'USB_DP1': 'USBH_DP', 'USB_DM1': 'USBH_DM', 'USB_DP2': 'OTG_DP', 'USB_DM2': 'OTG_DM',
    'OTG_VBUS': 'VBUS_IN', **{f'DSIHOST_{x}': 'NC' for x in ('CKP', 'CKN', 'D0P', 'D0N', 'D1P', 'D1N')}}, unit=3, ref='U1', rp=(105, 40), vp=(105, 43))
s.box(206, 14, 400, 130, 'STM32MP157DAA1(4/5 使用する信号)のまわり')
s.xtal4('24MHz NX2016SA', 235, 40, 'HSE_IN', 'HSE_XO', 'Crystal:Crystal_SMD_2016-4Pin_2.0x1.6mm', {'MPN': 'NX2016SA-24M (CL 8pF)'})
s.rows(290, 32, [('R', '0', 'HSE_XO', 'HSE_OUT'), ('C', '6.8p', 'HSE_IN', 'GND'), ('C', '6.8p', 'HSE_XO', 'GND'), ('XTAL2', '32.768kHz', 'LSE_IN', 'LSE_OUT'), ('C', '6.8p', 'LSE_IN', 'GND'), ('C', '6.8p', 'LSE_OUT', 'GND'), ('C', '10n', 'NRST_CORE', 'GND')], 10.16)
s.text(330, 30, '24MHz: AN5031 表16 の値\n(直列0Ω、6.8pF×2)', 1.4)
s.ic('Switch:SW_DIP_x03', 'SW', '起動元の切替', 355, 80, {'1': 'BOOT_V', '2': 'BOOT_V', '3': 'BOOT_V', '6': 'BOOT0', '5': 'BOOT1', '4': 'BOOT2'}, fp='Button_Switch_SMD:SW_DIP_SPSTx03_Slide_Copal_CVS-03xB_W5.9mm_P1mm', rp=(355, 70), vp=(355, 87))
s.two('R', '1k', 355, 100, 'VDD', 'BOOT_V')
s.text(312, 108, '1と3をON = microSD から起動(101)\n全部OFF = USB から書き込み(000)', 1.6)
s.box(13, 136, 200, 408, '信号の割り当て(4/5)')
s.ic(MPU, 'U', 'STM32MP157DAA1', 105, 235, {p[2]: (genlib.GPIO[p[2].split('/')[0]]) for p in k.pins(k.flat('linuxpc', 'STM32MP157DAA1')) if p[0] == 4}, unit=4, ref='U1', rp=(105, 152), vp=(105, 155))
s.box(206, 136, 400, 408, '未使用の端子(5/5)')
s.ic(MPU, 'U', 'STM32MP157DAA1', 303, 262, {p[2]: 'NC' for p in k.pins(k.flat('linuxpc', 'STM32MP157DAA1')) if p[0] == 5}, unit=5, ref='U1', rp=(303, 146), vp=(303, 149))
s.box(406, 14, 584, 130, 'デバッグ端子(SWD / JTAG)')
s.ic('Connector:Conn_ARM_JTAG_SWD_10', 'J', 'SWD/JTAG', 490, 70, {'VTref': 'VDD', 'GND': 'GND', 'GNDDetect': 'GND', 'KEY': 'NC', '~{RESET}': 'NRST', 'SWCLK/TCK': 'JTCK', 'SWDIO/TMS': 'JTMS', 'SWO/TDO': 'JTDO', 'NC/TDI': 'JTDI'}, fp='Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD', rp=(480, 52), vp=(505, 52), fields={'取付': 'なし'})
s.text(412, 98, '薄くするため、部品は付けずに平らな接点だけ残す。\n調べるときは、ここに端子をはんだ付けする。', 1.6)
s.box(406, 136, 584, 220, '動作ランプ')
s.rows(490, 158, [('R', '1k', '3V3', 'LED_A1'), ('LED', '緑 動作中', 'LED_RUN', 'LED_A1'), ('R', '1k', '3V3', 'LED_A2'), ('LED', '赤 起動状態', 'LED_BOOT', 'LED_A2')], 12.7)

# ───────── 5. 無線 ─────────
s = Sheet(P, 5, 'wireless.kicad_sch', '5 無線 (Wi-Fi・Bluetooth)', 'A4')
s.box(13, 14, 165, 158, 'Sterling-LWB+ 453-00085(アンテナ付きモジュール、技適 201-210737)')
s.ic('linuxpc:Sterling-LWB+', 'U', 'Sterling-LWB+ 453-00085', 92, 78, {'VDD_3V3': 'VSYS', 'VDD_VIO': 'VDD', **{f'SDIO_D{i}': f'WL_D{i}' for i in range(4)}, 'SDIO_CMD': 'WL_CMD', 'SDIO_CLK': 'WL_SCK', 'WL_REG_ON': 'WL_REG_ON', 'WL_HOST_WAKE': 'WL_HOST_WAKE', '32KHZ_OSC_IN': 'WL_32K',
    'BT_UART_RXD': 'BT_RXD', 'BT_UART_TXD': 'BT_TXD', 'BT_UART_CTS_L': 'BT_CTS', 'BT_UART_RTS_L': 'BT_RTS', 'BT_REG_ON': 'BT_REG_ON', 'BT_DEV_WAKE': 'BT_DEV_WAKE', 'BT_HOST_WAKE': 'BT_HOST_WAKE', 'GND': 'GND', **{n: 'NC' for n in ('BT_PCM_CLK', 'BT_PCM_SYNC', 'BT_PCM_IN', 'BT_PCM_OUT', 'WL_GPIO_1', 'WL_GPIO_2', 'CLK_REQ')}}, far=('29',), fields={'MPN': '453-00085C', '要確認': '電源は 3.2〜4.8V。電池が減ったときの送信中の電圧を試作で測る'})
s.text(18, 138, 'Wi-Fi は SDMMC2、Bluetooth は USART2。ST の評価基板 STM32MP157-DK2 と同じ組み合わせにして、\nLinux の設定を流用しやすくした。\n32.768kHz の時計は CPU の RTC から出す(これがないとモジュールは起動しない)。', 1.5)
s.box(171, 14, 284, 158, '信号の抵抗')
s.pack('47k', 228, 45, [f'WL_D{i}' for i in range(4)], ['VDD'] * 4)
s.rows(228, 76, [('R', '47k', 'WL_CMD', 'VDD'), ('R', '22', 'WL_CK', 'WL_SCK')], 10.16)
s.text(177, 104, 'データと CMD は 10k〜100k で引き上げる(資料の指定)。\nクロックの 22Ω は CPU のすぐ横に置く。', 1.4)
s.box(13, 164, 172, 198, '電源のコンデンサとアンテナ')
s.bank(24, 184, 'VSYS', [n100, u10, u22]); s.bank(58, 184, 'VDD', [n100, u1])
s.text(80, 171, 'アンテナの下と周りは、全部の層で銅箔を置かない(資料の指定 7.92×6.55mm。左右はさらに広げた)。\nモジュールの上端は基板の端にそろえる。画面の金属の裏板とも重ならない位置に置く。\n\n日本で使うとき: モジュールの認証番号は 201-210737。製品の表示には技適マークと番号、次の文を入れるよう勧められている。\n「当該機器には電波法に基づく、技術基準適合証明等を受けた特定無線設備を装着している」', 1.15)

# ───────── 6. 音 ─────────
s = Sheet(P, 6, 'audio.kicad_sch', '6 音 (アンプ・スピーカー)', 'A4')
s.box(13, 14, 185, 125, 'MAX98357A(デジタルの音を直接スピーカーへ)')
s.pack('33', 55, 45, ['SND_BCLK', 'SND_LRCLK', 'SND_DIN', 'NC'], ['AMP_BCLK', 'AMP_LRCLK', 'AMP_DIN', 'NC'])
s.ic('linuxpc:MAX98357A', 'U', 'MAX98357AETE', 135, 55, {'DIN': 'AMP_DIN', 'BCLK': 'AMP_BCLK', 'LRCLK': 'AMP_LRCLK', '~{SD_MODE}': 'AMP_SD', 'GAIN_SLOT': 'VSYS', 'GND': 'GND', 'VDD': 'VSYS', 'PAD': 'GND', 'NC': 'NC', 'OUTP': 'SPK_P', 'OUTN': 'SPK_N'}, rp=(180, 50), vp=(180, 52), fields={'MPN': 'MAX98357AETE+T'})
s.two('R', '634k 1%', 55, 72, 'SND_EN', 'AMP_SD')
s.bank(125, 105, 'VSYS', [n100, u10])
s.text(18, 92, 'SND_EN = 3.3V で鳴る(左右を混ぜて1つにする)、0V で停止。\n634k は資料の表6(3.3V のとき)の値。', 1.4)
s.box(191, 14, 284, 125, 'スピーカー(8Ω、25×9×3mm)')
s.ic('Device:Speaker', 'LS', 'AS02508MS', 238, 50, {'1': 'SPK_P', '2': 'SPK_N'}, fp='linuxpc:SPK_AS02508MS', rp=(238, 38), vp=(238, 41), fields={'MPN': 'PUI Audio AS02508MS'})
s.text(196, 78, '音量の上限: 6dB 設定で 最大 8.1dBV = 2.5V → 8Ω で約0.8W。\nスピーカーの定格 1W より小さい。電池が減ると少し下がる。\n大きな音と低い音には、裏側に密閉した空間(約1cc)が要る。\nケースで作る。', 1.4)

# ───────── 7. USB-C(機器をつなぐ側) ─────────
s = Sheet(P, 7, 'usb.kicad_sch', '7 USB-C (キーボードなどをつなぐ)', 'A4')
s.box(13, 14, 172, 130, 'TPS25810(つながったときだけ 5V を出す、500mA)')
s.ic('linuxpc:TPS25810', 'U', 'TPS25810', 92, 50, {'IN1': '+5V', 'IN2': '+5V', 'AUX': '+5V', 'EN': 'USBH_EN', 'CHG': 'GND', 'CHG_HI': 'GND', 'REF': 'USBH_REF', 'REF_RTN': 'USBH_RTN', 'OUT': 'USBH_VBUS', 'CC1': 'USBH_CC1', 'CC2': 'USBH_CC2', '~{FAULT}': 'USBH_FAULTN', 'GND': 'GND', 'PAD': 'GND',
    **{f'~{{{n}}}': 'NC' for n in ('LD_DET', 'UFP', 'POL', 'AUDIO', 'DEBUG')}}, fields={'MPN': 'TPS25810RVCR'})
s.rows(50, 90, [('R', '100k 1%', 'USBH_REF', 'USBH_RTN'), ('R', '100k', '3V3', 'USBH_EN'), ('R', '100k', '3V3', 'USBH_FAULTN')], 10.16)
s.bank(105, 108, '+5V', [u22, n100]); s.bank(140, 108, 'USBH_VBUS', [u10, n100])
s.box(178, 14, 284, 130, 'USB Type-C 端子')
s.ic('Connector:USB_C_Receptacle_USB2.0_16P', 'J', 'USB-C 機器用', 210, 55, usbc('USBH_VBUS', 'USBH_DP', 'USBH_DM', 'USBH_CC1', 'USBH_CC2'), fp=FP_USBC, rp=(302, 37), vp=(310, 39.5), fields={'MPN': 'USB4105-GF-A'})
s.ic('Power_Protection:USBLC6-2SC6', 'D', 'USBLC6-2SC6', 232, 108, {'1': 'USBH_DP', '6': 'USBH_DP', '3': 'USBH_DM', '4': 'USBH_DM', '5': 'USBH_VBUS', '2': 'GND'}, rp=(241, 101), vp=(244, 118))
s.box(13, 136, 172, 170, '使い方')
s.text(18, 146, 'CPU の USB(480Mbps)に直接つなぐ。ハブは載せない。\nキーボードとマウスを同時に使うときは、市販の USB-C ハブを1つつなぐ。\n電流は 500mA まで。電池で動いているときも使えるが、その分だけ電池が早く減る。\n大きな電流が要る機器には、電源付きのハブを使う。', 1.8)

# ───────── 8. SD・シリアル・拡張 ─────────
s = Sheet(P, 8, 'sd_console.kicad_sch', '8 microSD・操作用USB・拡張端子', '"User" 420 330')
s.box(13, 14, 205, 150, 'microSD(ここから Linux を起動)')
s.ic('Connector:Micro_SD_Card_Det_Hirose_DM3AT', 'J', 'microSD', 70, 55, {'DAT2': 'SD_D2', 'DAT3/CD': 'SD_D3', 'CMD': 'SD_CMD', 'VDD': 'VDD_SD', 'CLK': 'SDC_CK', 'VSS': 'GND', 'DAT0': 'SD_D0', 'DAT1': 'SD_D1', 'DET_B': 'GND', 'DET_A': 'SD_CD', 'SHIELD': 'GND'}, fp='Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5', rp=(60, 33), vp=(75, 33))
s.pack('47k', 135, 40, ['SD_D0', 'SD_D1', 'SD_D2', 'SD_D3'], ['VDD_SD'] * 4)
s.rows(135, 62, [('R', '47k', 'SD_CMD', 'VDD_SD'), ('R', '22', 'SD_CK', 'SDC_CK'), ('R', '47k', 'SD_CD', 'VDD')], 7.62)
for j, n in enumerate((('SD_D1', 'SD_D0', 'SD_D2', 'SD_D3'), ('SDC_CK', 'SD_CMD', None, None))):
    s.ic('Power_Protection:TPD4E05U06DQA', 'D', 'TPD4E05U06', 55 + j * 80, 112, {p: x or 'NC' for p, x in zip(('1', '2', '4', '5'), n)} | {'3': 'GND', '8': 'GND'} | {p: 'NC' for p in ('6', '7', '9', '10')}, rp=(68 + j * 80, 98), vp=(72 + j * 80, 100.5))
s.bank(180, 95, 'VDD_SD', [n100, u10])
s.box(211, 14, 407, 150, '操作用USB(PC につないで Linux の文字画面を見る)')
s.ic('Connector:USB_C_Receptacle_USB2.0_16P', 'J', 'USB-C 操作用', 236, 55, usbc('CON_VBUS', 'CON_DP', 'CON_DM', 'CON_CC1', 'CON_CC2'), fp=FP_USBC, rp=(228, 32), vp=(236, 34.5), fields={'MPN': 'USB4105-GF-A'})
s.ic('Interface_USB:CP2102N-Axx-xQFN24', 'U', 'CP2102N-A02-GQFN24', 350, 65, {'VIO': '3V3', 'VDD': '3V3', 'VREGIN': '3V3', 'VBUS': 'CON_VDET', '~{RST}': 'CON_RSTN', 'D+': 'CON_DP', 'D-': 'CON_DM', 'GND': 'GND', 'RXD': 'CON_RXD', 'TXD': 'CON_TXD', 'NC': 'NC',
    **{n: 'NC' for n in ('~{RI}/CLK', '~{WAKEUP}/GPIO.3', 'RS485/GPIO.2', '~{RXT}/GPIO.1', '~{TXT}/GPIO.0', '~{SUSPEND}', 'SUSPEND', '~{RTS}', '~{DTR}', '~{DSR}', '~{DCD}', '~{CTS}')}}, rp=(330, 32), vp=(340, 34.5), fields={'MPN': 'CP2102N-A02-GQFN24', '要確認': 'メーカー資料を入手できず未照合。発注前に確認'})
s.rows(250, 90, [('R', '5.1k', 'CON_CC1', 'GND'), ('R', '5.1k', 'CON_CC2', 'GND'), ('R', '22.1k 1%', 'CON_VBUS', 'CON_VDET'), ('R', '47.5k 1%', 'CON_VDET', 'GND'), ('R', '1k', '3V3', 'CON_RSTN'), ('R', '1k', 'UART4_TX', 'CON_RXD'), ('R', '1k', 'CON_TXD', 'UART4_RX')], 8.255 if 0 else 7.62)
s.ic('Power_Protection:USBLC6-2SC6', 'D', 'USBLC6-2SC6', 310, 118, {'1': 'CON_DP', '6': 'CON_DP', '3': 'CON_DM', '4': 'CON_DM', '5': 'CON_VBUS', '2': 'GND'}, rp=(319, 111), vp=(322, 128))
s.two('R', '10k', 375, 118, 'VDD', 'UART4_TX'); s.bank(375, 138, '3V3', [n100, u4])
s.box(13, 156, 205, 285, '拡張端子(初代 Raspberry Pi と同じ並びの26ピン)')
H = ['3V3', '+5V', 'EXP_SDA', '+5V', 'EXP_SCL', 'GND', 'EXP_IO7', 'EXP_TXD', 'GND', 'EXP_RXD', 'EXP_IO11', 'EXP_IO12', 'EXP_IO13', 'GND', 'EXP_IO15', 'EXP_IO16', '3V3', 'EXP_IO18', 'EXP_MOSI', 'GND', 'EXP_MISO', 'EXP_IO22', 'EXP_SCK', 'EXP_CE0', 'GND', 'EXP_CE1']
s.ic('Connector_Generic:Conn_02x13_Odd_Even', 'J', '拡張', 100, 205, {str(i + 1): n for i, n in enumerate(H)}, fp='Connector_PinHeader_2.54mm:PinHeader_2x13_P2.54mm_Vertical', rp=(101, 184), vp=(101, 225), fields={'取付': 'なし'})
s.text(135, 180, '薄くするため、ピンは付けずに穴だけ残す。\n電子工作で使うときに、ピンか線をはんだ付けする。\n5V は USB 機器用と合わせて 1.1A まで。', 1.5)
s.rows(70, 250, [('R', '2.2k', '3V3', 'EXP_SDA'), ('R', '2.2k', '3V3', 'EXP_SCL')], 10.16)

# ───────── 9. タッチ画面 ─────────
s = Sheet(P, 9, 'display.kicad_sch', '9 タッチ画面 7インチ', '"User" 420 330')
s.box(13, 14, 130, 285, '画像信号の直列抵抗 22Ω(並びは画面の端子と同じ)')
for i in range(7): s.pack('22', 70, 36 + i * 36, [f'LCD_{n}' for n in tft[i * 4:i * 4 + 4]], [f'TFT_{n}' for n in tft[i * 4:i * 4 + 4]])
s.box(136, 14, 262, 285, '画面の50ピン端子')
pins = {'1': 'BL_A', '2': 'BL_A', '3': 'BL_K', '4': 'BL_K', '5': 'GND', '6': 'LCD_VCOM', '7': '3V3', '8': 'TFT_MODE', '9': 'TFT_DE', '10': 'TFT_VS', '11': 'TFT_HS', **{str(12 + i): f'TFT_B{7 - i}' for i in range(8)}, **{str(20 + i): f'TFT_G{7 - i}' for i in range(8)}, **{str(28 + i): f'TFT_R{7 - i}' for i in range(8)},
        '36': 'GND', '37': 'TFT_CLK', '38': 'GND', '39': 'TFT_LR', '40': 'TFT_UD', '41': 'LCD_VGH', '42': 'LCD_VGL', '43': 'LCD_AVDD', '44': 'LCD_RSTN', '45': 'NC', '46': 'LCD_VCOM', '47': 'TFT_DITHB', '48': 'GND', '49': 'NC', '50': 'NC', 'MP': 'GND'}
s.ic('Connector_Generic_MountingPin:Conn_01x50_MountingPin', 'J', 'FH12-50S-0.5SH', 205, 112, pins, fp='Connector_FFC-FPC:Hirose_FH12-50S-0.5SH_1x50-1MP_P0.50mm_Horizontal', rp=(205, 44), vp=(205, 46), far=('8', '36', '38', '47'), fields={'MPN': 'FH12-50S-0.5SH(55)'})
s.sym('Mechanical:Housing', 'LCD1', 'ER-TFT070A2-6 タッチ付', 150, 212, fp='linuxpc:LCD_ER-TFT070A2-6_CTP', rp=(160, 210), vp=(160, 213), just='left', fields={'MPN': 'ER-TFT070A2-6 + ER-TPC070-6(静電容量タッチ)'})
s.text(142, 224, '7インチ 1024×600、静電容量タッチ(FT5316)。\n画面用とタッチ用の2本のケーブルがある。\n端子の並びは画面の資料 ER-TFT070A2-6 の 4.1 のとおり。', 1.6)
s.bank(150, 262, '3V3', [n100, u10]); s.bank(180, 262, 'LCD_AVDD', [n100, u1_25]); s.bank(202, 262, 'LCD_VGH', [n330]); s.bank(217, 262, 'LCD_VGL', [n330]); s.bank(232, 262, 'LCD_VCOM', [u1])
s.box(268, 14, 407, 120, '画面の照明(電池 → 約9.6V、167mA)')
s.ic('Driver_LED:TPS61165DBV', 'U', 'TPS61165DBV', 335, 42, {'VIN': 'VSYS', 'CTRL': 'TFT_BL', 'COMP': 'BL_COMP', 'GND': 'GND', 'SW': 'BL_SW', 'FB': 'BL_K'}, far=('2',), fields={'MPN': 'TPS61165DBVR'})
s.rows(300, 68, [('L', '10uH 1A', 'VSYS', 'BL_SW', 'Inductor_SMD:L_1210_3225Metric'), ('SCH', 'MBR0540', 'BL_A', 'BL_SW'), ('C', '4.7u', 'VSYS', 'GND', C('0603')), ('C', '4.7u 50V', 'BL_A', 'GND', C('1206')), ('C', '220n', 'BL_COMP', 'GND')], 8.89)
s.rows(365, 68, [('R', '1.2 1%', 'BL_K', 'GND', 'Resistor_SMD:R_0603_1608Metric'), ('R', '100k', 'TFT_BL', 'GND')], 8.89)
s.text(335, 87, '電流 = 0.2V ÷ 1.2Ω = 約167mA(画面の上限は 180mA)\n画面を外しても 38V で自動停止する。\n明るさは CPU の PWM(5〜100kHz)で変える。', 1.4)
s.box(268, 126, 407, 205, 'タッチの10ピン端子')
s.ic('Connector_Generic_MountingPin:Conn_01x10_MountingPin', 'J', 'FH12-10S-0.5SH', 300, 160, {'1': 'GND', '2': 'TOUCH_SDA', '3': 'TOUCH_SCL', '4': 'TOUCH_RSTN', '5': 'TOUCH_INTN', '6': 'NC', '7': '3V3', '8': '3V3', '9': 'GND', '10': 'GND', 'MP': 'GND'}, fp='Connector_FFC-FPC:Hirose_FH12-10S-0.5SH_1x10-1MP_P0.50mm_Horizontal', fields={'MPN': 'FH12-10S-0.5SH(55)'})
s.rows(365, 143, [('R', '2.2k', '3V3', 'TOUCH_SCL'), ('R', '2.2k', '3V3', 'TOUCH_SDA'), ('R', '10k', '3V3', 'TOUCH_INTN'), ('R', '10k', 'TOUCH_RSTN', 'GND')], 10.16)
s.bank(330, 190, '3V3', [n100, u4])
s.box(268, 211, 407, 285, '画面の向きと動作の設定(抵抗を付ける側で選ぶ)')
for i, (n, hi) in enumerate((('TFT_MODE', 1), ('TFT_LR', 1), ('TFT_UD', 0), ('TFT_DITHB', 1))):
    for x, on, a_, b_ in ((300, hi, '3V3', n), (365, not hi, n, 'GND')): s.two('R', '10k', x, 228 + i * 10.16, a_, b_, fields=None if on else {'取付': 'なし'})
s.text(273, 268, '画面の資料には、H と L のどちらでどうなるかが書かれていない。販売元に確認し、\n違っていたら抵抗を反対側に付け替える(左=H、右=L。初めは MODE・L/R・DITHB を H、U/D を L)。', 1.4)

# ───────── 10. 充電と電池 ─────────
s = Sheet(P, 10, 'battery.kicad_sch', '10 充電と電池', '"User" 420 330')
s.box(13, 14, 265, 165, '充電IC BQ25606(使いながら充電できる。強さは抵抗で決まり、ソフトでは変えられない)')
s.ic('linuxpc:BQ25606', 'U', 'BQ25606', 135, 62, {'VBUS': 'VBUS_CHG', 'VAC': 'VBUS_CHG', 'PMID': 'CHG_PMID', 'D+': 'NC', 'D-': 'NC', '~{CE}': 'GND', 'OTG': 'GND', 'ILIM': 'CHG_ILIM', 'ICHG': 'CHG_ICHG', 'VSET': 'NC', 'TS': 'CHG_TS',
    'SW': 'CHG_SW', 'BTST': 'CHG_BTST', 'REGN': 'CHG_REGN', 'SYS': 'VSYS', 'BAT': 'VBAT', 'STAT': 'CHG_STAT', '~{PG}': 'CHG_PGN', 'GND': 'GND', 'PAD': 'GND'}, far=('13', '8'), fields={'MPN': 'BQ25606RGER', '要確認': 'D+/D- を開放にして ILIM の設定が効くことを試作で確かめる'})
s.rows(45, 100, [('L', '1uH', 'CHG_SW', 'VSYS'), ('C', '47n', 'CHG_BTST', 'CHG_SW'), ('R', '562 1%', 'CHG_ICHG', 'GND'), ('R', '953 1%', 'CHG_ILIM', 'GND'), ('R', '536 1%', 'CHG_ILIM', 'ILIM_15')], 10.16)
s.rows(110, 100, [('R', '9.76k 1%', 'CHG_REGN', 'CHG_TS'), ('R', '1M 1%', 'CHG_TS', 'GND'), ('R', '10k', 'VDD', 'CHG_PGN'), ('R', '2.2k', 'VSYS', 'LED_CHG'), ('LED', '橙 充電中', 'CHG_STAT', 'LED_CHG')], 10.16)
s.bank(150, 105, 'VBUS_CHG', [('1u 25V', C('0603'))]); s.bank(165, 105, 'CHG_PMID', [('10u 25V', C('0805'))]); s.bank(180, 105, 'CHG_REGN', [u4]); s.bank(195, 105, 'VSYS', [u10, u10]); s.bank(217, 105, 'VBAT', [u10])
s.text(150, 122, '充電電流 = 677 ÷ 562 = 1.2A(4000mAh の電池に対して 0.3倍で、弱め)\n入力の上限 = 478 ÷ 953 = 0.5A。1.5A 以上の充電器なら 536Ω も加わり 1.4A になる\n充電の終わり 4.2V(VSET は開放)。10時間で終わらなければ自動で止まる\n電池が約 0〜44度 の外なら充電しない(抵抗 9.76k と 1M で決まる)。約31度より上では 4.1V までにする。温度センサーがつながっていないときも充電しない\n橙のランプ: 点灯=充電中、消灯=完了か電池で動作中、点滅=異常', 1.5)
s.box(271, 14, 407, 165, '充電器の見分け TUSB320')
s.ic('Interface_USB:TUSB320', 'U', 'TUSB320', 335, 55, {'VDD': 'VSYS', 'GND': 'GND', '~{EN}': 'GND', 'PORT': 'GND', 'ADDR': 'NC', 'VBUS_DET': 'VBUS_DET', 'CC1': 'CC1', 'CC2': 'CC2', 'SDA/OUT1': 'CC_OUT1', 'SCL/OUT2': 'NC', '~{INT}/OUT3': 'NC', 'ID': 'NC'}, fields={'MPN': 'TUSB320RWBR'})
s.ic('74xGxx:74LVC1G07', 'U', 'SN74LVC1G07', 335, 100, {'2': 'CC_OUT1', '4': 'ILIM_15', '5': 'VSYS', '3': 'GND', '1': 'NC'}, fp='Package_TO_SOT_SMD:SOT-353_SC-70-5', fields={'MPN': 'SN74LVC1G07DCKR'}, rp=(345, 90), vp=(345, 92.5))
s.rows(305, 122, [('R', '887k 1%', 'VBUS_IN', 'VBUS_DET'), ('R', '200k', 'VSYS', 'CC_OUT1')], 10.16); s.bank(365, 125, 'VSYS', [n100, n100])
s.text(276, 143, '充電器が「1.5A 以上出せる」と知らせると OUT1 が下がり、入力の上限を上げる。\nパソコンなどの普通の USB では 0.5A のまま。電池が空でも CC の抵抗(5.1k)は働く。', 1.4)
s.box(13, 171, 265, 288, '電池と残量計 BQ27441')
s.ic('Connector_Generic_MountingPin:Conn_01x03_MountingPin', 'J', '電池', 45, 205, {'1': 'BAT_CONN', '2': 'CHG_TS', '3': 'GND', 'MP': 'GND'}, fp='Connector_Molex:Molex_Pico-Lock_504050-0391_1x03-1MP_P1.50mm_Horizontal', fields={'MPN': '504050-0391', '要確認': '電流の定格と、相手側の部品(504051-0301)'})
s.rows(105, 195, [('F', '4A', 'BAT_CONN', 'BAT_P'), ('R', '10m 1% 1W', 'BAT_P', 'VBAT', 'Resistor_SMD:R_1206_3216Metric')], 12.7)
s.ic('linuxpc:BQ27441-G1A', 'U', 'BQ27441-G1A', 195, 205, {'BAT': 'BAT_P', 'SRP': 'BAT_P', 'SRN': 'VBAT', 'VDD': 'GAUGE_VDD', 'BIN': 'GAUGE_BIN', 'SDA': 'TOUCH_SDA', 'SCL': 'TOUCH_SCL', 'GPOUT': 'GAUGE_INTN', 'VSS': 'GND', 'PAD': 'GND'}, fields={'MPN': 'BQ27441DRZR-G1A'})
s.rows(105, 230, [('R', '10k', 'GAUGE_BIN', 'GND'), ('R', '10k', 'VDD', 'GAUGE_INTN')], 10.16); s.bank(150, 235, 'BAT_P', [u1]); s.bank(170, 235, 'GAUGE_VDD', [('470n', C('0402'))])
s.sym('Mechanical:Housing', 'BT1', '電池 4000mAh', 235, 235, fp='linuxpc:BAT_LiPo_1S_60x90', rp=(245, 233), vp=(245, 236), just='left', fields={'MPN': '未定(1セル 4000mAh 前後、保護回路と温度センサー付き)'})
s.flag('BAT_P', 195, 240); s.flag('VBAT', 215, 240)
s.text(18, 252, '電池は 1セル 3.7V 4000mAh 前後、保護回路と 10kΩ の温度センサー(103AT 型)が付いたもの。日本で売るときの決まり(PSE)の扱いがはっきりしたものを選ぶ。\n線の並び: 1番 = +、2番 = 温度センサー、3番 = −。電池の線の並びは製品ごとに違う。つなぐ前に必ず電圧計で確かめる(逆につなぐと壊れる)。\n残量計は Linux の標準の部品 bq27xxx で読める(I2C 0x55、タッチと同じ線)。電池の容量は、はじめに Linux から書き込む。\nつなぐ・外すときは電源を切る。', 1.5)
s.box(271, 171, 407, 288, '電気の流れ')
s.text(276, 182, 'USB-C → ヒューズ → BQ25606 → VSYS(3.5〜4.4V)→ 本体\n                                   ↕\n                                 電池\n\n・USB-C をつないでいる間は、USB の電気で動きながら余りで充電する\n・本体が使う電気が USB より多いときは、電池が足りない分を出す\n・USB-C を抜くと、切れ目なく電池に切り替わる\n・本体を止める電圧は約 3.3V(STPMIC1A が決める)\n  Linux では 3.5V くらいで先に電源を切る設定にする', 1.6)

# ───────── 11. 画面用の電源 ─────────
s = Sheet(P, 11, 'lcd_power.kicad_sch', '11 画面用の電源', '"User" 420 330')
s.box(13, 14, 130, 130, '入り口のスイッチ(画面を消している間は電気を使わない)')
s.ic('Power_Management:TPS22917DBV', 'U', 'TPS22917DBV', 70, 50, {'VIN': 'VSYS', 'ON': 'LCD_EN', 'GND': 'GND', 'VOUT': 'LCD_VIN', 'QOD': 'LCD_QOD', 'CT': 'LCD_CT'}, far=('4',), fields={'MPN': 'TPS22917DBVR'})
s.rows(70, 75, [('R', '100k', 'LCD_EN', 'GND'), ('C', '1n', 'LCD_CT', 'VSYS'), ('R', '100', 'LCD_VIN', 'LCD_QOD'), ('R', '100k', 'LCD_RSTN', 'GND')], 10.16)
s.bank(25, 90, 'VSYS', [u1]); s.bank(105, 90, 'LCD_VIN', [u10, u10])
s.text(18, 114, '入れる順番: 3V3 → LCD_EN → (約20ms 待つ) → LCD_RSTN を上げる → 画像信号 → 照明', 1.4)
s.box(136, 14, 407, 285, 'TPS65150(資料の図17 と同じ構成。電圧は画面の資料 4.3 に合わせた)')
s.ic('linuxpc:TPS65150', 'U', 'TPS65150', 250, 62, {'VIN': 'LCD_VIN', 'CTRL': 'LCD_VIN', 'DRVN': 'LCD_DRVN', 'FBN': 'LCD_FBN', 'REF': 'LCD_REF', 'FDLY': 'LCD_FDLY', 'COMP': 'LCD_COMP', 'ADJ': 'LCD_ADJ', 'DLY1': 'LCD_DLY1', 'DLY2': 'LCD_DLY2', 'IN': 'LCD_VCIN',
    'SW': 'LCD_SW', 'SUP': 'LCD_AVDD', 'FB': 'LCD_FB', 'DRVP': 'LCD_DRVP', 'FBP': 'LCD_FBP', 'CPI': 'LCD_CPI', 'VGH': 'LCD_VGH', 'VCOM': 'LCD_VCOM', 'GD': 'NC', 'PGND': 'GND', 'GND': 'GND', 'PAD': 'GND'}, fields={'MPN': 'TPS65150RGER'})
s.rows(170, 115, [('L', '4.7uH', 'LCD_VIN', 'LCD_SW'), ('SCH', 'MBR0540', 'LCD_AVDD', 'LCD_SW'), ('R', '750k 1%', 'LCD_AVDD', 'LCD_FB'), ('R', '102k 1%', 'LCD_FB', 'GND'), ('C', '27p', 'LCD_AVDD', 'LCD_FB')], 10.16)
s.rows(235, 115, [('R', '750k 1%', 'LCD_VGL', 'LCD_FBN'), ('R', '150k 1%', 'LCD_FBN', 'LCD_REF'), ('C', '220n', 'LCD_REF', 'GND'), ('C', '330n 50V', 'LCD_DRVN', 'LCD_CN', C('0603')), ('C', '330n 50V', 'LCD_VGL', 'GND', C('0603'))], 10.16)
s.rows(300, 115, [('R', '1M 1%', 'LCD_CPI', 'LCD_FBP'), ('R', '73.2k 1%', 'LCD_FBP', 'GND'), ('C', '330n 50V', 'LCD_DRVP', 'LCD_CP', C('0603')), ('C', '330n 50V', 'LCD_CPI', 'GND', C('0603')), ('C', '1u 25V', 'LCD_AVDD', 'GND', C('0603'))], 10.16)
s.rows(365, 115, [('R', '200k 1%', 'LCD_AVDD', 'LCD_VCIN'), ('R', '100k 1%', 'LCD_VCIN', 'GND'), ('C', '1n', 'LCD_VCIN', 'GND'), ('C', '1u', 'LCD_VCOM', 'GND')], 10.16)
s.rows(170, 180, [('R', '33k', 'LCD_COMP', 'LCD_COMP2'), ('C', '470p', 'LCD_COMP2', 'GND'), ('C', '100n', 'LCD_VIN', 'LCD_FDLY')], 10.16)
s.rows(235, 180, [('C', '22p', 'LCD_ADJ', 'GND'), ('C', '10n', 'LCD_DLY1', 'GND'), ('C', '10n', 'LCD_DLY2', 'GND')], 10.16)
for x, v, m in ((300, '負の電圧用', {'1': 'LCD_VGL', '3': 'LCD_CN', '2': 'GND'}), (365, '正の電圧用', {'1': 'LCD_AVDD', '3': 'LCD_CP', '2': 'LCD_CPI'})): s.ic('Diode:BAT54S', 'D', 'BAT54S', x, 185, m, rp=(x, 172), vp=(x, 174.5)); s.text(x - 8, 208, v, 1.4)
s.bank(150, 225, 'LCD_AVDD', [('10u 25V', C('0805')), ('10u 25V', C('0805'))]); s.flag('LCD_AVDD', 150, 250); s.flag('LCD_CPI', 170, 250)
s.text(185, 218, '画面が必要とする電圧と、この回路の計算値\nAVDD  9.4〜9.8V      1.146 × (1 + 750k/102k) = 9.57V\nVGL   −6.6〜−5.4V   −1.213 × 750k/150k = −6.07V\nVGH   17〜19V        1.214 × (1 + 1M/73.2k) = 17.8V(AVDD の2倍から作るので余裕は約0.8V)\nVCOM  3.0〜3.5V      9.57 × 100k/300k = 3.19V\n入る順番は AVDD → VGL → VGH → VCOM(IC が自動で守る)。\nVCOM は画面1枚ごとに最適値が違う。ちらつくときは抵抗を変えて合わせる。\n位相補償(33k + 470pF、27pF)は、資料の表1の入力 3.3V の行の値。', 1.6)

if __name__ == '__main__':
    ov = []
    def t(x, y, m, z, b=False): ov.append(f'(text "{k.esc(m)}" (exclude_from_sim no) (at {x} {y} 0) (effects (font (size {z} {z}){" (bold yes)" if b else ""}) (justify left top)) (uuid "{k.uid("ov", x, y)}"))')
    t(30, 25, 'NEMOTO ONE  7インチのLinux端末  全体構成', 5, True)
    t(30, 38, 'CPU: STM32MP157DAA1 (Cortex-A7 800MHz ×2)   メモリ: DDR3L 512MB   画面: 7インチ 1024×600 タッチ   無線: Wi-Fi 4 + Bluetooth 5.2(技適あり)\n音: 小型スピーカー   USB-C ×3(充電 / 機器用 / 操作用)   microSD 起動   電源: 充電式電池(1セル、4000mAh 前後)', 2.5)
    t(30, 58, '状態: 試作前の設計(rev 0.1)。基板の配線と図面の検査は済み。実測と第三者の確認はまだ行っていません。', 2.5)
    single = k.save(P, OUT, ov)
    print('片側しかつながっていない信号:', single)
    pro = {'board': {}, 'meta': {'filename': 'linux-pc.kicad_pro', 'version': 3}, 'schematic': {}, 'sheets': []}
    if not os.path.exists(OUT + '/linux-pc.kicad_pro'): json.dump(pro, open(OUT + '/linux-pc.kicad_pro', 'w'))
    open(OUT + '/sym-lib-table', 'w').write('(sym_lib_table\n  (version 7)\n  (lib (name "linuxpc")(type "KiCad")(uri "${KIPRJMOD}/lib/linuxpc.kicad_sym")(options "")(descr ""))\n)\n')
    open(OUT + '/fp-lib-table', 'w').write('(fp_lib_table\n  (version 7)\n  (lib (name "linuxpc")(type "KiCad")(uri "${KIPRJMOD}/lib/linuxpc.pretty")(options "")(descr ""))\n)\n')
    print('部品数', sum(1 for s in P.sheets for i in s.items if i.startswith('(symbol') and '"#' not in i.split('Reference')[1][:8]))
