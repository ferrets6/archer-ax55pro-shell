#!/bin/bash
# Costruisce firmware stock (1.4.3 o 1.5.1) + Remote Shell (telnet/SSH configurabili dalla web UI). Solo offline, non flasha niente.
# Uso (WSL): bash scripts/build.sh [143|151]   (default 143)
# Richiede: ~/ax/<ver>/root (rootfs estratto come root), fw/fw<ver>.dec, ~/venv-fw (ubi_reader).
set -euo pipefail

P=$(cd "$(dirname "$0")/.." && pwd)       # radice del progetto
V=${1:-143}
case $V in 143|151) ;; *) echo "versione: 143 o 151"; exit 1;; esac
SRC=${AX_DIR:-~/ax}/$V                 # rootfs estratto (ubi_reader + unsquashfs come root)
W=${AX_DIR:-~/ax}/build$V
OUT=$P/fw/out
LEB=126976                       # PEB 128 KiB - 2 * 2048 (EC + VID header)

mkdir -p "$OUT"
sudo rm -rf "$W"; mkdir -p "$W"

# --- rootfs modificato: Amministrazione > "Remote Shell (Telnet / SSH)". Nessuna chiave né password
# nell'immagine: tutto si imposta dalla web UI (sezione remote_shell di /etc/config/administration;
# un file nuovo in /etc/config verrebbe scartato da TP-Link al boot).
O=$P/scripts/overlay
sudo cp -a "$SRC/root" "$W/root"
sudo install -m 0755 -o root -g root "$O/etc/init.d/lan_shell" "$W/root/etc/init.d/lan_shell"
sudo ln -s ../init.d/lan_shell "$W/root/etc/rc.d/S99zzzzzzzlan_shell"
sudo install -m 0644 -o root -g root "$O/usr/lib/lua/luci/controller/admin/lan_shell.lua" \
	"$W/root/usr/lib/lua/luci/controller/admin/lan_shell.lua"
# pagina Amministrazione: il chunk Vite che contiene la card della gestione remota (nome diverso per versione)
JS=$(for f in "$SRC"/root/www/webpages/js/index-*.js.gz; do zcat "$f" | grep -q '"remoteRef"' && echo "$f"; done; true)
[ $(echo "$JS" | wc -l) = 1 ] && [ -n "$JS" ] || { echo "chunk Amministrazione non univoco: $JS"; exit 1; }
python3 -I "$P/scripts/patch_webui.py" "$JS" "$W/admin.js.gz"
JS=$W/root/${JS#$SRC/root/}
sudo install -m 0644 -o root -g root "$W/admin.js.gz" "$JS"
# /etc/passwd e /etc/shadow restano stock (root:x:): la password SSH, se attivata, la scrive lan_shell

# NIENTE opzioni xz (-Xbcj, -Xdict-size): il kernel TP-Link vuole opzioni da 12 byte nel suo formato
# e rifiuta quelle standard da 8 → rootfs non montabile → bootloop (successo il 2026-12-04).
sudo mksquashfs "$W/root" "$W/rootfs.sqfs" -comp xz -b 256K -noappend -no-xattrs -quiet
sudo chown "$USER" "$W/rootfs.sqfs"

# --- kernel: volume originale, tagliato alla totalsize del FIT
K=$(ls "$SRC"/img/*/*kernel*)
FIT_SIZE=$(python3 -c "import struct,sys; print(struct.unpack('>I', open(sys.argv[1],'rb').read(8)[4:])[0])" "$K")
head -c "$FIT_SIZE" "$K" > "$W/kernel.itb"

# --- UBI con lo stesso layout dell'originale: 2 volumi, kernel riservato 50 LEB
cat > "$W/ubinize.cfg" <<CFG
[kernel]
mode=ubi
image=$W/kernel.itb
vol_id=0
vol_type=static
vol_size=$((50 * LEB))
vol_name=kernel

[ubi_rootfs]
mode=ubi
image=$W/rootfs.sqfs
vol_id=1
vol_type=dynamic
vol_name=ubi_rootfs
CFG
ubinize -m 2048 -p 128KiB -s 2048 -x 1 -o "$W/ubi.img" "$W/ubinize.cfg"

NAME=AX55ProV1-${V:0:1}.${V:1:1}.${V:2:1}-shell-nosign.bin
~/venv-fw/bin/python -I "$P/scripts/fwimg.py" build "$P/fw/fw$V.dec" "$W/ubi.img" "$OUT/$NAME"
~/venv-fw/bin/python -I "$P/scripts/fwimg.py" check "$OUT/$NAME"
sha256sum "$OUT/$NAME"
