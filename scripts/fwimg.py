#!/usr/bin/env python3
"""Header firmware TP-Link Archer AX55 Pro (formato "fwup" con fw-type).

  fwimg.py build <header_src_decifrato> <ubi.img> <out.bin>
  fwimg.py check <file.bin> [special_id]

build: prende l'header (0..UBI#) dal firmware decifrato, mette fw-type:Proud
(non in tabella -> nvrammanager usa solo MD5 salato, niente RSA/anti-downgrade),
accoda l'UBI, riscrive dimensione e MD5.
check: replica la logica di nvrammanager 1.4.3 (disassemblata, fn 0x1f6cc/0x13be4).
"""
import hashlib
import struct
import sys

SALT = bytes.fromhex('7a2b15ed9b98596de504ab44ac2a9f4e')
UBI_OFF = 0x1199
SIZE_MIN, SIZE_MAX = 0x1814, 0x3701814  # limiti letti in nvrammanager
FW_TYPE_TABLE = {'Cloud': 2}            # unica voce della tabella in .data


def salted_md5(img):
    return hashlib.md5(SALT + img[0x14:]).digest()


def build(hdr_src, ubi, out):
    src = open(hdr_src, 'rb').read()
    assert src[UBI_OFF:UBI_OFF + 4] == b'UBI#', 'UBI non a 0x1199 nella sorgente'
    assert src[0x14:0x22] == b'fw-type:Cloud\n'
    img = bytearray(src[:UBI_OFF] + open(ubi, 'rb').read())
    img[0x1c:0x1e] = b'Pr'                     # fw-type:Cloud -> fw-type:Proud
    img[0:4] = struct.pack('>I', len(img))
    img[4:0x14] = salted_md5(img)
    open(out, 'wb').write(img)


def check(img, special_id='45550000'):
    """Ritorna lista di errori (vuota = l'immagine passa)."""
    err = []
    n = len(img)
    hdr_size = struct.unpack('>I', img[:4])[0]
    if not (SIZE_MIN < n <= SIZE_MAX and SIZE_MIN < hdr_size <= SIZE_MAX and n >= hdr_size):
        err.append(f'dimensione fuori limiti: file {n} header {hdr_size}')
    if hdr_size != n:
        err.append(f'dimensione header {hdr_size} != file {n}')
    fw_type = img[0x14:0x14 + 264].split(b'\n')[0]
    if not fw_type.startswith(b'fw-type:'):
        err.append('manca fw-type')
    mode = FW_TYPE_TABLE.get(fw_type[8:].decode(errors='replace'), 1)
    if mode != 1:
        err.append(f'fw-type {fw_type!r} in tabella: servirebbe firma RSA')
    elif salted_md5(img) != img[4:0x14]:
        err.append('MD5 salato errato')
    sl = img[0x1014:UBI_OFF]
    if b'support-list' not in sl or f'product_name:Archer AX55 Pro,product_ver:1.0.0,special_id:{special_id}}}'.encode() not in sl:
        err.append(f'support-list non contiene AX55 Pro special_id {special_id}')
    if img[UBI_OFF:UBI_OFF + 4] != b'UBI#':
        err.append('UBI non a 0x1199')
    sq = img.find(b'hsqs', UBI_OFF)  # superblock: inizio del primo LEB di ubi_rootfs
    problem = squashfs_kernel_check(img[sq:sq + 128]) if sq > 0 else 'squashfs non trovato'
    if problem:
        err.append(problem)
    return err


def squashfs_kernel_check(sb):
    """Regola di squashfs_xz_comp_opts del kernel 1.4.3 (va 0x80489c08, disassemblata):
    opzioni assenti -> default; presenti -> lunghezza >= 12 e dizionario a offset 8 (2^n o 2^n+2^(n+1))."""
    if sb[:4] != b'hsqs':
        return 'superblock squashfs non trovato'
    comp, flags = struct.unpack_from('<HxxH', sb, 20)[0], struct.unpack_from('<H', sb, 24)[0]
    if comp != 4:
        return f'compressore {comp} != xz'
    if not flags & 0x400:
        return None
    hdr = struct.unpack_from('<H', sb, 96)[0]
    length = hdr & 0x7fff
    if not hdr & 0x8000 or length < 12:
        return f'opzioni xz di {length} byte: il kernel ne vuole almeno 12 (rootfs non montabile)'
    d = struct.unpack_from('<I', sb, 98 + 8)[0]
    n = (d & -d).bit_length() - 1
    if d != 1 << n and d != (1 << n) + (1 << (n + 1)):
        return f'dizionario {d} non valido per il kernel'
    return None


def selftest(img):
    sb = bytearray(96) + bytearray(16)
    sb[:4] = b'hsqs'
    struct.pack_into('<H', sb, 20, 4)
    assert squashfs_kernel_check(bytes(sb)) is None                        # senza opzioni: ok
    struct.pack_into('<H', sb, 24, 0x400)
    struct.pack_into('<HII', sb, 96, 0x8008, 0x40000, 8)                   # 8 byte standard (il bootloop)
    assert squashfs_kernel_check(bytes(sb)), 'selftest: opzioni da 8 byte non rilevate'
    struct.pack_into('<HIII', sb, 96, 0x800c, 0x9001c, 0x400090, 0x40000)  # formato TP-Link originale
    assert squashfs_kernel_check(bytes(sb)) is None, 'selftest: originale TP-Link rifiutato'
    # un byte cambiato nel payload deve far fallire il controllo
    bad = bytearray(img)
    bad[-100] ^= 0xff
    assert check(bytes(bad)), 'selftest: byte alterato non rilevato'
    bad = bytearray(img)
    bad[0x1c:0x1e] = b'Cl'
    assert check(bytes(bad)), 'selftest: fw-type Cloud non rilevato'


if __name__ == '__main__':
    if sys.argv[1] == 'build':
        build(*sys.argv[2:5])
        print('scritto', sys.argv[4])
    elif sys.argv[1] == 'check':
        data = open(sys.argv[2], 'rb').read()
        errors = check(data, *sys.argv[3:4])
        selftest(data)
        print('CHECK OK' if not errors else 'CHECK FALLITO: ' + '; '.join(errors))
        sys.exit(1 if errors else 0)
