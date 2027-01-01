import sys, time, os, json, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from calgary_link import Link

OUT = os.path.normpath(os.path.join(HERE, "..", "docs", "dump", "capture_20261230"))
os.makedirs(OUT, exist_ok=True)
CH = os.path.join(OUT, "changes.txt")

lk = Link()
START = 0x0000
SIZE = 0x1C0
CHUNK = 0x32
PERIOD = 0.5

def snap():
    out = bytearray()
    for off in range(START, START + SIZE, CHUNK):
        n = min(CHUNK, START + SIZE - off)
        for attempt in range(4):
            try:
                out += lk.read('E', off, n, wait=0.3, retries=1)
                break
            except Exception:
                time.sleep(0.25)
        else:
            out += b'\xEE' * n   # errore di lettura
    return bytes(out)

prev = None
last_saved = None
t0 = time.time()
print('capture start', time.strftime('%H:%M:%S'), flush=True)
while True:
    s = snap()
    now = datetime.datetime.now().strftime('%H:%M:%S')
    if prev is None:
        open(os.path.join(OUT, 'snap_start.bin'), 'wb').write(s)
        print(now, 'primo snapshot', len(s), flush=True)
    else:
        diffs = [(i, prev[i], s[i]) for i in range(len(s)) if prev[i] != s[i]]
        if diffs:
            line = now + ' ' + ' '.join('%04X:%02X>%02X' % d for d in diffs[:40])
            print(line, flush=True)
            with open(CH, 'a') as f:
                f.write(line + '\n')
            fn = os.path.join(OUT, 'snap_%s.bin' % time.strftime('%H%M%S'))
            open(fn, 'wb').write(s)
            last_saved = fn
    prev = s
    if time.time() - t0 > 1200:  # max 20 min
        break
    time.sleep(PERIOD)
open(os.path.join(OUT, 'snap_end.bin'), 'wb').write(prev)
print('capture end', time.strftime('%H:%M:%S'), flush=True)
