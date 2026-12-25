# 基板の文字 (finish.py から読み込む)。label は指定位置に一番近い空き場所へ置く
label('+', 92, 38.4, 1.4, rad=2); label('-', 92, 25.6, 1.4, rad=2)
label('CHARGE', 86.4, 9.4, 1.1); label('USB', 10, 66, 1.1); label('BATTERY', 94, 42, 1.1)
label('microSD', 47.5, 22.4, 1.1); label('CONSOLE', 32.6, 9.6, 1.0); label('Wi-Fi + BT', 60.5, 22.4, 1.0, rad=7); label('SPEAKER', 23.5, 63.6, 1.1)
label('PWR', 11.2, 9.8, .9); label('RESET', 17.6, 9.8, .9); label('BOOT', 15.8, 17.6, .9); label('1+3 ON : SD', 15.8, 19.4, .8, bold=False); label('ALL OFF : USB', 15.8, 20.9, .8, bold=False)
label('JTAG', 14.6, 33.8, .9); label('GPIO', 4.6, 43.6, 1.0); label('CHG', 21.1, 5.4, .8); label('ON', 24.4, 5.4, .8); label('1', 1.0, 10.2, .8); label('26', 8.6, 40.7, .8)
# 名前とマーク。MARK を 'root'(根のT) か 'chip'(TNチップ) に変えると差し替わる
MARK, NAME, MX, MY = 'root', 'NEMOTO ONE', 88.6, 67.6
boxes['F'] += [[MX - 6, MY - 7.6, MX + 6, MY + 7.4], [MX - 11, MY + 8, MX + 11, MY + 11]]
mark.place(b, MARK, MX + OX, MY + OY, 12); mark.words(b, NAME, MX + OX, MY + 9.6 + OY, 2.1, 'Futura')
label('NEMOTO ONE  rev 0.1  2026-12-25', 52, 78.6, .85, bold=False)
label('LCD', 83, 62.5, 1.1, side='B'); label('TOUCH', 11.4, 41, 1.1, side='B')
BX, BY = 32, 60
boxes['B'] += [[BX - 10, BY - 12.5, BX + 10, BY + 12.5], [BX - 16.5, BY + 13, BX + 16.5, BY + 18.5]]
mark.place(b, MARK, BX + OX, BY + OY, 20, 'B', gold=False); mark.words(b, NAME, BX + OX, BY + 15.6 + OY, 3.1, 'Futura', 'B', gold=False)
label('7inch Linux 端末  rev 0.1', 57, 57, 1.3, side='B'); label('STM32MP157 + DDR3L 512MB', 57, 60, 1.0, side='B', bold=False); label('試作前・未検証', 57, 63, 1.2, side='B', bold=False); label('発注前に第三者の確認が必要', 57, 65.5, 1.0, side='B', bold=False)
