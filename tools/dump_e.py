import sys, time, os, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from calgary_link import Link

OUT = os.path.normpath(os.path.join(HERE, "..", "docs", "dump"))
os.makedirs(OUT, exist_ok=True)
lk = Link()

# 1) dump completo E 0x0000..0x0400 a blocchi di 0x0E poi 0x32 (come Omnicard)
data = bytearray()
first = lk.read('E', 0, 0x0E)
data += first
print("0000-000D:", first.hex().upper())
addr = 0x0E
CH = 0x32
fails = 0
while addr < 0x0400:
    try:
        d = lk.read('E', addr, CH, wait=0.35, retries=1)
        data += d
    except Exception as e:
        print("ERR @%04X: %s" % (addr, e))
        data += bytes([0xFF] * CH)
        fails += 1
        if fails > 3:
            print("troppi errori, stop")
            break
    addr += CH
fn = os.path.join(OUT, "eeprom_E_0000-0400.bin")
open(fn, "wb").write(data)
print("dump:", fn, len(data), "byte")

# 2) prova tipi M e S a basso indirizzo
for k in ('M', 'S'):
    try:
        d = lk.read(k, 0, 0x0E, wait=0.4, retries=1)
        print(k, "0000 len 0E ->", d.hex().upper())
    except Exception as e:
        print(k, "ERR", e)

# 3) lista file
print(os.listdir(OUT))
