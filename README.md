# Archer AX55 Pro v1 (EU) — stock firmware + LAN root shell

Builds TP-Link's **stock** firmware (1.4.3 or 1.5.1) with one addition: a
**Remote Shell (Telnet / SSH)** card in *Advanced > System > Administration*.
Everything is off by default; nothing (keys, passwords) is baked into the image.

- Telnet on/off (user `root`, TP-Link's fixed password, see below)
- SSH on/off, port, password authentication on/off, root password, authorized keys
- LAN only (bound to the br-lan address; the stock firewall drops WAN input)
- Settings survive reboots, power cycles and firmware updates

Tested on two AX55 Pro v1.0 (EU, `special_id 45550000`): 1.4.3 and 1.5.1, stock → custom → custom.

## Findings

**Image format** (same in 1.2.3 / 1.4.3 / 1.5.1): `0x00` size BE, `0x04` MD5 = md5(salt `7a2b15ed…` ‖ file[0x14:]),
`0x14` `fw-type:…`, `0x112` RSA version, `0x130` signature, `0x1014` support-list / soft-version, `0x1199` UBI
(static `kernel` FIT + dynamic `ubi_rootfs` squashfs-xz, PEB 128 KiB, page 2048).
1.4.3 / 1.5.1 are RSA-2048 PSS signed and AES-128-CBC encrypted from 0x230; key/IV come from the PSS salt,
recoverable with the public key ([tplink_decrypt](https://github.com/sidhantgoel/tplink_decrypt)).

**Upgrade check** (`nvrammanager -c/-u`, disassembled, same logic in 1.2.3 / 1.4.3 / 1.5.1): only `fw-type:Cloud`
is in the table → RSA signature + anti-downgrade. Any other fw-type (here `Proud`, as in
[tp-link-ax55-fw-hacks](https://github.com/lmadarassy/tp-link-ax55-fw-hacks)) → salted MD5 + support-list only.
No dm-verity, no FIT signature, no rootfs hash at boot.

**squashfs xz options — the bootloop trap.** TP-Link's kernel `squashfs_xz_comp_opts` expects its own ≥12-byte
options block (dictionary at offset 8). `mksquashfs -Xbcj arm` writes the standard 8-byte block → `-EIO`,
rootfs not mountable, panic, bootloop (and A/B fallback does *not* kick in). Build the squashfs **without any `-X`
option** (no options block → defaults). `scripts/fwimg.py check` rejects images that would bootloop.
The 1.5.1 kernel handles this identically.

**Root password.** TP-Link's busybox `login` ignores `/etc/shadow` for root:
the password is `md5("TProuter" + product_name)[:8]` (`getfirm MODEL`), same in 1.4.3 and 1.5.1.

**Dropbear 2019.78 (TP-Link build).** Needs `-L` or every shell/exec request fails; reads keys only from
`/etc/dropbear/authorized_keys`; built **without shadow support** (root's hash must be in `/etc/passwd`);
no ed25519. `-C` = login with the web account (`admin` only). Tether app uses its own dropbear on port 20001.

**Config persistence.** `/etc/config` is rebuilt at boot from the user-config partition merged with the factory
*default-config* partition: only config files that exist in default-config survive — a new file
(`/etc/config/foo`) is dropped even if shipped in the rootfs. New *sections* inside known configs do survive,
so settings live in section `remote_shell` of `/etc/config/administration`.

**Remote management blocks upgrades.** When the request does not come from the LAN, the dispatcher calls
`checktypes.check_safe_request`, which denies firmware upgrade, config backup/restore/factory reset, account
changes and VPN uploads. The web UI shows no error: the upload just does nothing. Upgrade from the LAN.

**Other:** `/` is overlayfs on tmpfs (runtime changes are lost); `rootfs-backup` copies the running image to the
other slot after 20 min of uptime; no `uci` CLI (use the Lua cursor; its `commit` also writes flash).

## Build

Linux/WSL with `ubi_reader` (pip), `squashfs-tools`, `mtd-utils` (`ubinize`), `u-boot-tools`.

```sh
# 1. download the official firmware from TP-Link, decrypt it (writes <file>.dec)
python3 tplink_decrypt/decrypt.py AX55ProV1-up-all-ver1-5-1-...bin
cp AX55ProV1-up-all-ver1-5-1-...dec fw/fw151.dec

# 2. extract volumes and rootfs into ~/ax/151 (override with AX_DIR)
mkdir -p ~/ax/151 && cd ~/ax/151
python3 -c "import sys;d=open(sys.argv[1],'rb').read();open('ubi.img','wb').write(d[0x1199:])" <path>/fw/fw151.dec
ubireader_extract_images -o img ubi.img
sudo unsquashfs -d root img/ubi.img/*ubi_rootfs*

# 3. build (+ check) → fw/out/AX55ProV1-1.5.1-shell-nosign.bin
bash scripts/build.sh 151
```

Flash from the stock web UI (*Firmware Update*, local file), **from the LAN**. To go back, flash the official
firmware: from the web UI if it is not older than the running one, otherwise from the U-Boot recovery
(hold reset at power-on, PC at 192.168.0.10, http://192.168.0.1), which has no version check.

Before anything else, dump every `/proc/mtd` partition: ART (radio calibration) and tp_data are per-device and
cannot be recreated. `scripts/dump.py` does it over telnet and checks each md5 against the router.

## Files

| | |
|---|---|
| `scripts/build.sh` | rootfs + overlay → squashfs → UBI → image |
| `scripts/fwimg.py` | header build / check (replicates `nvrammanager` + the squashfs rule) |
| `scripts/patch_webui.py` | adds the card to the compiled Vite chunk (profiles for 1.4.3 and 1.5.1) |
| `scripts/overlay/` | `/etc/init.d/lan_shell` (service) and the luci controller `admin/lan_shell` |
| `scripts/tn.py`, `scripts/dump.py` | run commands / dump mtd over telnet |

No warranty: a bad image can brick the router; recovery requires physical access.
