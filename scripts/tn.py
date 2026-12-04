#!/usr/bin/env python3
"""Esegue comandi sul router via telnet (login root) e stampa l'output.
uso: python tn.py <ip> <file_password> "<comandi>" [timeout_s]
Nota: per root il login TP-Link ignora /etc/shadow; la password è md5("TProuter"+modello)[:8]."""
import socket
import sys
import time

MARK = '__FINE_TN__'


def _clean(sock, data):
    """Rifiuta le negoziazioni telnet (IAC) e restituisce il testo."""
    out, i = bytearray(), 0
    while i < len(data):
        if data[i] == 255 and i + 2 < len(data):
            cmd, opt = data[i + 1], data[i + 2]
            if cmd in (251, 252):
                sock.send(bytes([255, 254, opt]))
            elif cmd in (253, 254):
                sock.send(bytes([255, 252, opt]))
            i += 3
        else:
            out.append(data[i])
            i += 1
    return bytes(out)


def run(ip, pwfile, cmds, timeout=60):
    s = socket.create_connection((ip, 23), timeout=5)
    s.settimeout(0.5)
    buf, step, t0 = b'', 0, time.time()
    while time.time() - t0 < timeout:
        try:
            d = s.recv(1 << 16)
            if not d:
                break
            buf += _clean(s, d)
            t0 = time.time() if step == 3 else t0  # in uscita: timeout = silenzio, non durata
        except socket.timeout:
            pass
        if step == 0 and b'login:' in buf:
            s.send(b'root\n'); step = 1
        elif step == 1 and b'assword:' in buf:
            s.send(open(pwfile).read().strip().encode() + b'\n'); step = 2; buf = b''
        elif step == 2 and b'incorrect' in buf:
            raise SystemExit('login fallito')
        elif step == 2 and buf.rstrip().endswith(b'#'):
            # il router fa l'eco dei comandi: il marcatore è spezzato per non comparire nell'eco
            s.send(f"{cmds}; echo {MARK[:5]}''{MARK[5:]}\n".encode()); step = 3; buf = b''
        elif step == 3 and MARK.encode() in buf:
            break
    s.close()
    text = buf.decode(errors='replace').replace('\r', '')
    if step != 3 or MARK not in text:
        raise SystemExit(f'TIMEOUT, step {step}:\n{text[-2000:]}')
    body = text.split(MARK)[0]
    return body.split('\n', 1)[1] if body.startswith('stty') else body


if __name__ == '__main__':
    print(run(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]) if len(sys.argv) > 4 else 60))
