#!/usr/bin/env python3
"""Dump di partizioni mtd via telnet (gzip + hexdump), verificato con md5 calcolato sul router.
uso: python dump.py <ip> <file_password> <dir_out> mtd9 mtd13 ...  (solo lettura sul router)"""
import gzip
import hashlib
import os
import re
import sys

from tn import run

ip, pwfile, outdir, parts = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
os.makedirs(outdir, exist_ok=True)
names = dict(re.findall(r'^(mtd\d+): \S+ \S+ "([^"]+)"', run(ip, pwfile, 'cat /proc/mtd'), re.M))
for p in parts:
    out = run(ip, pwfile,
              # marcatori spezzati ('') così l'eco del comando non li contiene
              f"md5sum /dev/{p}; echo HEX_''INIZIO; gzip -c /dev/{p} | hexdump -v -e '32/1 \"%02x\" \"\\n\"'; echo HEX_''FINE",
              timeout=120)
    want = re.search(r'^([0-9a-f]{32})\s+/dev/' + p, out, re.M).group(1)
    hexdata = re.sub(r'[^0-9a-f]', '', out.split('HEX_INIZIO', 1)[1].split('HEX_FINE', 1)[0])
    data = gzip.decompress(bytes.fromhex(hexdata))
    got = hashlib.md5(data).hexdigest()
    fn = os.path.join(outdir, f"{p}_{names.get(p, '').replace(':', '_')}.bin")
    open(fn, 'wb').write(data)
    print(f"{p:6} {names.get(p, '?'):14} {len(data):9} byte  md5 {got}  {'OK' if got == want else 'DIVERSO da router ' + want}", flush=True)
