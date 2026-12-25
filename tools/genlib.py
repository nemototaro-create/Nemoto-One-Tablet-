"""KiCad にない部品記号(STPMIC1A, Sterling-LWB+, TPS25810, BQ25606, BQ27441, TPS65150)と、見やすく分割したCPU記号を作る。
ピン番号の出典: STPMIC1=DS12792 Rev10 表3 / Sterling-LWB+=Ezurio 資料 v2.3 / TPS25810=TI SLVSCR1C / BQ25606=TI SLUSCK6C / BQ27441=TI SLUSBH1C / TPS65150=TI SLVS576B / CPU=KiCad標準ライブラリ"""
import re
import kigen as k

GPIO = dict(p.split() for p in '''PG7 LCD_CLK|PI10 LCD_HS|PI9 LCD_VS|PK7 LCD_DE|PH2 LCD_R0|PH3 LCD_R1|PA1 LCD_R2|PB0 LCD_R3|PA5 LCD_R4|PC0 LCD_R5|PJ5 LCD_R6|PJ6 LCD_R7|PJ7 LCD_G0|PJ8 LCD_G1|PJ9 LCD_G2|PJ10 LCD_G3|PJ11 LCD_G4|PI0 LCD_G5|PK1 LCD_G6|PK2 LCD_G7|PJ12 LCD_B0|PG12 LCD_B1|PJ14 LCD_B2|PJ15 LCD_B3|PI4 LCD_B4|PA3 LCD_B5|PK5 LCD_B6|PB9 LCD_B7|PF6 TFT_BL|PF8 LCD_EN|PF9 LCD_RSTN|PA2 TOUCH_INTN|PC1 TOUCH_RSTN|PZ0 TOUCH_SCL|PZ1 TOUCH_SDA|PD1 GAUGE_INTN|PA8 CHG_PGN|PD13 SND_BCLK|PD12 SND_LRCLK|PD11 SND_DIN|PB8 SND_EN|PG13 USBH_EN|PG14 USBH_FAULTN|PC8 SD_D0|PC9 SD_D1|PC10 SD_D2|PC11 SD_D3|PC12 SD_CK|PD2 SD_CMD|PK6 SD_CD|PZ4 PMIC_SCL|PZ5 PMIC_SDA|PA0 PMIC_INTN|PG11 UART4_TX|PB2 UART4_RX|PA13 LED_BOOT|PA14 LED_RUN|PB14 WL_D0|PB15 WL_D1|PB3 WL_D2|PB4 WL_D3|PE3 WL_CK|PG6 WL_CMD|PD10 WL_HOST_WAKE|PK3 WL_REG_ON|PI8 WL_32K|PD5 BT_RXD|PF4 BT_TXD|PD4 BT_CTS|PD3 BT_RTS|PA9 BT_REG_ON|PK4 BT_HOST_WAKE|PJ13 BT_DEV_WAKE|PA12 EXP_SDA|PA11 EXP_SCL|PB10 EXP_TXD|PB12 EXP_RXD|PE14 EXP_MOSI|PE13 EXP_MISO|PE12 EXP_SCK|PE11 EXP_CE0|PC2 EXP_CE1|PH15 EXP_IO7|PI2 EXP_IO11|PI13 EXP_IO12|PJ3 EXP_IO18|PH7 EXP_IO22|PI7 EXP_IO13|PI5 EXP_IO15|PI6 EXP_IO16'''.split('|'))
AF = dict(LCD_CLK='LTDC_CLK', LCD_HS='LTDC_HSYNC', LCD_VS='LTDC_VSYNC', LCD_DE='LTDC_DE', PMIC_SCL='I2C4_SCL', PMIC_SDA='I2C4_SDA', PMIC_INTN='PWR_WKUP1', EXP_SDA='I2C5_SDA', EXP_SCL='I2C5_SCL', EXP_TXD='USART3_TX', EXP_RXD='USART3_RX', EXP_MOSI='SPI4_MOSI', EXP_MISO='SPI4_MISO', EXP_SCK='SPI4_SCK', EXP_CE0='SPI4_NSS', TFT_BL='TIM16_CH1', TOUCH_SCL='I2C2_SCL', TOUCH_SDA='I2C2_SDA',
          WL_D0='SDMMC2_D0', WL_D1='SDMMC2_D1', WL_D2='SDMMC2_D2', WL_D3='SDMMC2_D3', WL_CK='SDMMC2_CK', WL_CMD='SDMMC2_CMD', WL_32K='RTC_LSCO', BT_RXD='USART2_TX', BT_TXD='USART2_RX', BT_CTS='USART2_RTS', BT_RTS='USART2_CTS', SND_BCLK='SAI2_SCK_A', SND_LRCLK='SAI2_FS_A', SND_DIN='SAI2_SD_A')

def symbol(name, ref, fp, ds, desc, units):
    out = [f'(symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)']
    for key, val, hide in (('Reference', ref, 0), ('Value', name, 0), ('Footprint', fp, 1), ('Datasheet', ds, 1), ('Description', desc, 1)):
        out.append(f'(property "{key}" "{val}" (at 0 0 0) (effects (font (size 1.27 1.27)){" (hide yes)" if hide else ""}))')
    for u, (left, right) in enumerate(units, 1):
        def slots(ps):
            pos, rows = {}, 0
            for p in ps:
                if p is None: rows += 1; continue
                if p[1] not in pos: pos[p[1]] = rows; rows += 1
            return pos, rows
        (lp, ln), (rp, rn) = slots(left), slots(right)
        h = max(ln, rn); top = (h // 2) * 2.54
        w = max([len(p[1]) for p in left if p] or [0]) + max([len(p[1]) for p in right if p] or [0])
        w = max(5, round((w * 1.1 + 6) / 5.08 + .5)) * 2.54
        out.append(f'(symbol "{name}_{u}_1" (rectangle (start {-w} {top+2.54:.2f}) (end {w} {top-h*2.54:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))')
        for ps, pos, x, a in ((left, lp, -w - 2.54, 0), (right, rp, w + 2.54, 180)):
            seen = set()
            for p in ps:
                if p is None: continue
                num, nm, typ = p; dup = nm in seen; seen.add(nm)
                if dup and typ in ('power_in', 'passive'): typ = 'passive'
                out.append(f'(pin {typ} line (at {x:.2f} {top-pos[nm]*2.54:.2f} {a}) (length 2.54){" (hide yes)" if dup else ""} (name "{nm}" (effects (font (size 1.27 1.27)))) (number "{num}" (effects (font (size 1.27 1.27)))))')
        out.append(')')
    return '\n'.join(out) + ')'

def cpu():
    ps = k.pins(k.flat('MCU_ST_STM32MP1', 'STM32MP157DAAx'))
    alts = {}
    for u in k.flat('MCU_ST_STM32MP1', 'STM32MP157DAAx'):
        if isinstance(u, list) and u[0] == 'symbol':
            for p in u:
                if isinstance(p, list) and p[0] == 'pin':
                    num = next(q[1] for q in p if isinstance(q, list) and q[0] == 'number'); alts[num] = {q[1] for q in p if isinstance(q, list) and q[0] == 'alternate'}
    left = {'pw': [], 'ddr': [], 'sys': []}; by = {}
    for _, num, nm, *_ in ps: by.setdefault(nm, []).append(num)
    take = lambda nm, t='bidirectional', new=None: [(n, new or nm, t) for n in sorted(by.pop(nm), key=lambda s: (len(s), s))]
    pw = lambda *n: sum((take(x, 'power_in') for x in n), [])
    A = (pw('VDDCORE', 'VDD', 'VBAT', 'VDD_ANA', 'VDD_PLL', 'VDD_PLL2', 'VDD_DSI', 'VDDQ_DDR') + pw('VDDA', 'VREF+', 'VDD3V3_USBHS', 'VDD3V3_USBFS') + take('BYPASS_REG1V8', 'input') + take('PDR_ON', 'input') + take('PDR_ON_CORE', 'input'),
         take('VDDA1V8_REG', 'passive') + take('VDDA1V8_DSI', 'passive') + take('VDDA1V1_REG', 'passive') + take('VDD1V2_DSI_REG', 'passive') + take('VDD1V2_DSI_PHY', 'passive') + take('DDR_VREF', 'passive') + take('DDR_ZQ', 'passive') + take('USB_RREF', 'passive') + [None] + pw('VSS', 'VSSA', 'VREF-', 'VSS_ANA', 'VSS_PLL', 'VSS_PLL2', 'VSS_DSI', 'VSS_USBHS'))
    g = lambda *n: sum((take(x) for x in n), [])
    B = (g(*[f'DDR_A{i}' for i in range(16)]) + [None] + g('DDR_BA0', 'DDR_BA1', 'DDR_BA2') + [None] + g('DDR_RASN', 'DDR_CASN', 'DDR_WEN', 'DDR_CSN', 'DDR_CKE', 'DDR_ODT', 'DDR_RESETN') + [None] + g('DDR_CLKP', 'DDR_CLKN') + [None] + take('DDR_ATO', 'passive') + take('DDR_DTO0', 'passive') + take('DDR_DTO1', 'passive'),
         sum((g(*[f'DDR_DQ{i}' for i in range(b * 8, b * 8 + 8)], f'DDR_DQM{b}', f'DDR_DQS{b}P', f'DDR_DQS{b}N') + [None] for b in range(4)), []))
    io = lambda nm: (nm, [n for n in by if n == nm or n.startswith(nm + '-') or n.startswith(nm + '/') or n.startswith(nm + '_')])
    def gp(nm, new):
        full = io(nm)[1]; assert len(full) == 1, (nm, full); return take(full[0], 'bidirectional', new)
    C = (take('BOOT0', 'input') + take('BOOT1', 'input') + take('BOOT2', 'input') + [None] + gp('PH0', 'PH0/OSC_IN') + gp('PH1', 'PH1/OSC_OUT') + gp('PC14', 'PC14/OSC32_IN') + gp('PC15', 'PC15/OSC32_OUT') + [None] + take('NRST', 'bidirectional') + take('NRST_CORE', 'passive') + take('PWR_ON', 'output') + take('PWR_LP', 'output') + [None] + g('ANA0', 'ANA1'),
         g('JTMS', 'JTCK', 'JTDO', 'JTDI', 'NJTRST') + [None] + g('USB_DP1', 'USB_DM1', 'USB_DP2', 'USB_DM2') + take('OTG_VBUS', 'passive') + [None] + g('DSIHOST_CKP', 'DSIHOST_CKN', 'DSIHOST_D0P', 'DSIHOST_D0N', 'DSIHOST_D1P', 'DSIHOST_D1N'))
    D = ([], [])
    prev = [None, None]
    for port, net in GPIO.items():
        side = 0 if net.startswith(('LCD', 'TFT', 'TOUCH', 'GAUGE', 'CHG', 'SND', 'USBH')) else 1
        grp = net.split('_')[0]
        if prev[side] and prev[side] != grp: D[side].append(None)
        prev[side] = grp
        pin = gp(port, None); num = pin[0][0]
        fn = AF.get(net) or (net.replace('LCD_', 'LTDC_') if re.match(r'LCD_[RGB]\d$', net) else net.replace('SD_', 'SDMMC1_') if net.startswith('SD_') and net != 'SD_CD' else net if net.startswith('UART4') else None)
        if fn: assert fn in alts[num], (port, fn)  # 実在する機能かを必ず確認
        D[side].append((num, f'{port}/{fn}' if fn else port, 'bidirectional'))
    rest = sorted(by, key=lambda n: (n[:2], int(''.join(c for c in n[2:4] if c.isdigit()) or 0)))
    assert all(n[0] == 'P' for n in rest), rest
    E_ = [t for n in rest for t in take(n)]
    h = (len(E_) + 1) // 2
    assert not by
    return symbol('STM32MP157DAA1', 'U', 'Package_BGA:ST_LFBGA-448_18x18mm_Layout22x22_P0.8mm', 'https://www.st.com/resource/en/datasheet/stm32mp157d.pdf', 'Cortex-A7 x2 800MHz + Cortex-M4, GPU, LFBGA448', [A, B, C, D, (E_[:h], E_[h:])])

def pmic():
    P = lambda s, t: [(n, nm, ty) for n, nm, ty in (x.split(':') for x in s.split())]
    L = '36:VIN:power_in 8:BUCK1IN:power_in 12:BUCK2IN:power_in 28:BUCK3IN:power_in 24:BUCK4IN:power_in _ 22:LDO16IN:power_in 19:LDO25IN:power_in 13:LDO3IN:power_in 42:VIO:power_in _ 33:VLXBST:passive 37:SWIN:power_in _ 17:PONKEYn:input 2:WAKEUP:input 44:PWRCTRL:input 1:RSTn:bidirectional 43:INTn:output 3:SDA:bidirectional 4:SCL:input _ 40:INTLDO:passive 41:AGND:power_in 15:GNDLDO:power_in'
    R = '7:VLX1:passive 5:VOUT1:passive 11:VLX2:passive 9:VOUT2:passive 29:VLX3:passive 31:VOUT3:passive 25:VLX4:passive 27:VOUT4:passive _ 23:LDO1OUT:power_out 18:LDO2OUT:power_out 14:LDO3OUT:power_out 39:LDO4OUT:power_out 20:LDO5OUT:power_out 21:LDO6OUT:power_out 16:VREFDDR:power_out _ 34:BSTOUT:power_out 35:VBUSOTG:power_out 38:SWOUT:power_out _ 6:PGND1:power_in 10:PGND2:power_in 30:PGND3:power_in 26:PGND4:power_in 32:PGND5:power_in 45:EPGND:power_in'
    side = lambda s: [None if x == '_' else tuple(x.split(':')) for x in s.split()]
    u = (side(L), side(R)); assert sorted(int(p[0]) for s in u for p in s if p) == list(range(1, 46))
    return symbol('STPMIC1A', 'U', 'linuxpc:STPMIC1_WFQFN-44-1EP_5x6mm_P0.4mm_EP3.6x4.6mm', 'https://www.st.com/resource/en/datasheet/stpmic1.pdf', 'STM32MP1用 電源管理IC (3.3V I/O, DDR3L)', [u])

side = lambda s: [None if x == '_' else tuple(x.split(':')) for x in s.split()]
def check(u, n): assert sorted(int(p[0]) for s in u for p in s if p) == list(range(1, n + 1)); return u

def wifi():
    """Sterling-LWB+ 453-00085(基板アンテナ付き)。出典: Ezurio の資料 v2.3 のピン表"""
    L = '5:VDD_3V3:power_in 20:VDD_VIO:power_in _ 22:SDIO_D0:bidirectional 23:SDIO_D1:bidirectional 25:SDIO_D2:bidirectional 27:SDIO_D3:bidirectional 26:SDIO_CMD:bidirectional 29:SDIO_CLK:input _ 12:WL_REG_ON:input 11:WL_HOST_WAKE:output _ 19:32KHZ_OSC_IN:input _ 34:BT_UART_RXD:input 33:BT_UART_TXD:output 32:BT_UART_CTS_L:input 31:BT_UART_RTS_L:output _ 21:BT_REG_ON:input 39:BT_DEV_WAKE:input 40:BT_HOST_WAKE:output'
    R = '38:BT_PCM_CLK:bidirectional 2:BT_PCM_SYNC:bidirectional 3:BT_PCM_IN:input 4:BT_PCM_OUT:output _ 10:WL_GPIO_1:bidirectional 9:WL_GPIO_2:bidirectional 13:CLK_REQ:output _ ' + ' '.join(f'{i}:NC{i}:no_connect' for i in (7, 8, 15, 16, 17, 35, 36, 37)) + ' _ ' + ' '.join(f'{i}:GND:power_in' for i in (1, 6, 14, 18, 24, 28, 30, *range(41, 48)))
    return symbol('Sterling-LWB+', 'U', 'linuxpc:Sterling-LWBplus_453-00085', 'https://www.ezurio.com/documentation/datasheet-sterling-lwb-0', 'Wi-Fi 4 + Bluetooth 5.2 モジュール, CYW43439, 基板アンテナ, 技適 201-210737', [check((side(L), side(R)), 47)])

def usbsrc():
    """TPS25810(USB-C の給電側)。出典: TI SLVSCR1C のピン表"""
    L = '2:IN1:power_in 3:IN1:power_in 4:IN2:power_in 5:AUX:power_in _ 6:EN:input 7:CHG:input 8:CHG_HI:input _ 10:REF:passive 9:REF_RTN:passive'
    R = '14:OUT:power_out 15:OUT:power_out 11:CC1:bidirectional 13:CC2:bidirectional _ 1:~{FAULT}:open_collector 20:~{LD_DET}:open_collector 19:~{UFP}:open_collector 18:~{POL}:open_collector 17:~{AUDIO}:open_collector 16:~{DEBUG}:open_collector _ 12:GND:power_in 21:PAD:power_in'
    return symbol('TPS25810', 'U', 'linuxpc:TPS25810_RVC0020A_WQFN-20-1EP_3x4mm_P0.5mm', 'https://www.ti.com/lit/ds/symlink/tps25810.pdf', 'USB Type-C 給電側の制御とスイッチ', [check((side(L), side(R)), 21)])

def charger():
    """BQ25606(USB から1セル電池を充電し、本体にも給電)。出典: TI SLUSCK6C 表7-1"""
    L = '24:VBUS:power_in 1:VAC:input _ 23:PMID:passive 3:D+:bidirectional 4:D-:bidirectional _ 9:~{CE}:input 6:OTG:input 8:ILIM:passive 10:ICHG:passive 12:VSET:passive 11:TS:input _ 2:NC:no_connect'
    R = '19:SW:passive 20:SW:passive 21:BTST:passive 22:REGN:passive _ 15:SYS:power_out 16:SYS:power_out 13:BAT:passive 14:BAT:passive _ 5:STAT:open_collector 7:~{PG}:open_collector _ 17:GND:power_in 18:GND:power_in 25:PAD:power_in'
    return symbol('BQ25606', 'U', 'Package_DFN_QFN:Texas_RGE0024H_VQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm_ThermalVias', 'https://www.ti.com/lit/ds/symlink/bq25606.pdf', '1セル用 充電IC, 最大3A, 電源の自動切替つき, 抵抗で設定', [check((side(L), side(R)), 25)])

def gauge():
    """BQ27441-G1A(電池の残量計)。出典: TI SLUSBH1C のピン表と図6"""
    L = '6:BAT:power_in 8:SRP:input 7:SRN:input _ 5:VDD:passive 10:BIN:input'
    R = '1:SDA:bidirectional 2:SCL:input 12:GPOUT:open_collector _ 3:VSS:power_in 13:PAD:power_in _ 4:NC4:no_connect 9:NC9:no_connect 11:NC11:no_connect'
    return symbol('BQ27441-G1A', 'U', 'linuxpc:BQ27441_DRZ0012A_VSON-12-1EP_2.5x4mm_P0.4mm', 'https://www.ti.com/lit/ds/symlink/bq27441-g1.pdf', '電池の残量計, I2C 0x55', [check((side(L), side(R)), 13)])

def bias():
    """TPS65150(液晶用の4種類の電圧)。出典: TI SLVS576B のピン表(VQFN-24)と図17"""
    L = '7:VIN:power_in 16:CTRL:input _ 21:DRVN:output 24:FBN:input 23:REF:passive _ 3:FDLY:passive 1:COMP:passive 17:ADJ:passive 5:DLY1:passive 6:DLY2:passive _ 14:IN:input'
    R = '8:SW:passive 9:SW:passive 12:SUP:power_in _ 4:FB:input 20:DRVP:output 15:FBP:input 19:CPI:power_in _ 18:VGH:power_out 13:VCOM:output 2:GD:open_collector _ 10:PGND:power_in 11:PGND:power_in 22:GND:power_in 25:PAD:power_in'
    return symbol('TPS65150', 'U', 'Package_DFN_QFN:VQFN-24-1EP_4x4mm_P0.5mm_EP2.45x2.45mm_ThermalVias', 'https://www.ti.com/lit/ds/symlink/tps65150.pdf', '液晶用電源 (AVDD / VGH / VGL / VCOM)', [check((side(L), side(R)), 25)])

def write(path):
    open(path, 'w').write('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n' + '\n'.join((cpu(), pmic(), wifi(), usbsrc(), charger(), gauge(), bias(), k.dump(['symbol', k.Q('MAX98357A')] + k.flat('Audio', 'MAX98357A')[2:]).replace('unspecified', 'passive'))) + ')\n')
