import sys, struct, time, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from calgary_link import Link

lk = Link()
print('ESP32:', lk.status())

# --- data/ora (Y) ---
y = lk.read('Y', 0, 7)
giorni = ['dom', 'lun', 'mar', 'mer', 'gio', 'ven', 'sab']
print('Orologio scheda: %02d/%02d/%d %02d:%02d:%02d (%s)' % (
    y[1], y[2], 2000 + y[0], y[3], y[4], y[5], giorni[y[6] % 7]))

# --- EEPROM: area parametri 0x0000-0x01A0 ---
E = lk.dump('E', 0, 0x1A0, chunk=0x32, wait=0.35)

def u16(off): return struct.unpack_from('<H', E, off)[0]
def u8(off): return E[off]

rows = [
    ('Air P1..P5 (g/s)', [u8(o) for o in range(0x30, 0x35)]),
    ('F.smoke OFF', u8(0x37)),
    ('TempTest 1..5 (°C)', [u16(o) for o in range(0xBB, 0xC5, 2)]),
    ('Time Reg. (s)', u8(0xC5)),
    ('Air 1Low..5Low', [u8(o) for o in range(0xC6, 0xCB)]),
    ('Air 1High..5High', [u8(o) for o in range(0xCB, 0xD0)]),
    ('PASCAL P1..P5', [u16(o) for o in range(0xD0, 0xDA, 2)]),
    ('AC min / AC max', (u16(0xDD), u16(0xDF))),
    ('Serv.UTE (kg)', u16(0xE4)),
    ('Pell. Kg CAT', u16(0xE6)),
    ('Start AC N°', u16(0xEA)),
    ('Time Go P1..P5', [u16(o) for o in range(0xEE, 0xF7, 2)]),
    ('Plus 1..5 time', [u16(o) for o in range(0x11D, 0x127, 2)]),
]
for name, v in rows:
    print('  %-22s %s' % (name, v))
print('primissimo byte E: %02X %02X ... (identità)' % (E[0], E[1]), E[:14].hex().upper())
print('flag 0x000E:', E[0x0E])
