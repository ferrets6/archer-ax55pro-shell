# Hardware info (Archer AX55 Pro v1.0 EU, stock 1.5.1, booted from rootfs_1)

- `runtime-1.5.1.dts`: device tree as passed by U-Boot (`/sys/firmware/fdt`, decompiled with dtc).
  MAC addresses in it are Qualcomm placeholders, not the unit's.
- `dmesg-1.5.1.txt`: full boot log. Unit MAC addresses, SSIDs and UBIFS UUIDs are redacted.
- `mtd-fw_printenv.txt`: `/proc/mtd`, `fw_printenv` (no bad CRC), cpuinfo.

Machine model: `Qualcomm Technologies, Inc. IPQ5018/AP-MP03.3`, machid 0x8040002.
