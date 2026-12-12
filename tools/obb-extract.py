#!/usr/bin/env python3
"""Extract Final Fantasy Dimensions' main.obb (FFDL one-pack archive).

Format (from MtxFileManager::CreateFileTable_ModeOnePack / OpenFileForResource in libjniproxy.so 1.2.0):
every byte of the file except the 4-byte magic is XORed with 0x14 (the key GameClass passes to
SetFileInfo_ModeOnePack).

  0x00  "FFDL"
  0x04  u32 archive size (the 1.2.0 file has 16 more bytes after it, unused by the game)
  0x08  u32 N = number of packs
  0x0C  u32 pack_offset[N + 1]        pack i spans pack_offset[i] .. pack_offset[i+1]
  pack 0 = file table:
    +0x00 "FFDL"
    +0x04 u32 entries_off, +0x08 u32 names_off   (relative to the table)
    entries_off: u32 count, then count * 24-byte entries, sorted by name (binary-searched):
      i32 name_off   name = length byte at names_off + name_off, then the NUL-terminated string
      i32 size       bytes stored
      i32 size2      (equal to size for every file in 1.2.0)
      i32 pack       index into pack_offset
      i32 offset     within the pack
      i32 flags      (0 for every file in 1.2.0)

Usage: tools/obb-extract.py <main.obb> <out dir> [--list]
"""
import os
import struct
import sys

KEY = 0x14
XOR = bytes(b ^ KEY for b in range(256))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        sys.exit(__doc__)
    src, out = args
    list_only = "--list" in sys.argv

    with open(src, "rb") as f:
        data = f.read()

    def dec(off, n):
        return data[off:off + n].translate(XOR)

    if data[:4] != b"FFDL":
        sys.exit("not an FFDL archive")
    total, npacks = struct.unpack("<2I", dec(4, 8))
    if total > len(data):
        sys.exit(f"truncated: header says {total} bytes, file has {len(data)}")
    # 1.2.0 has a 16-byte trailer after the archive (it contains the full file size, big-endian,
    # at +8). The game never reads it.
    packs = struct.unpack(f"<{npacks + 1}I", dec(0x0C, (npacks + 1) * 4))

    table = dec(packs[0], packs[1] - packs[0])
    if table[:4] != b"FFDL":
        sys.exit("file table has no FFDL magic")
    entries_off, names_off = struct.unpack("<2I", table[4:12])
    (count,) = struct.unpack("<I", table[entries_off:entries_off + 4])

    files = []
    for i in range(count):
        e = entries_off + 4 + i * 24
        name_off, size, size2, pack, offset, flags = struct.unpack("<6i", table[e:e + 24])
        nlen = table[names_off + name_off]
        name = table[names_off + name_off + 1:names_off + name_off + 1 + nlen].decode("ascii")
        start = packs[pack] + offset
        if size != size2 or flags != 0 or not (packs[pack] <= start and start + size <= packs[pack + 1]):
            sys.exit(f"unexpected entry {i} {name}: size {size}/{size2} flags {flags} pack {pack} off {offset}")
        files.append((name, pack, start, size))

    if list_only:
        for name, pack, start, size in files:
            print(f"{pack:3d} 0x{start:08x} {size:9d} {name}")
        return

    for name, _pack, start, size in files:
        path = os.path.join(out, name)
        os.makedirs(os.path.dirname(path) or out, exist_ok=True)
        with open(path, "wb") as g:
            g.write(dec(start, size))
    print(f"{len(files)} files, {sum(s for *_, s in files)} bytes, {npacks} packs -> {out}")


if __name__ == "__main__":
    main()
