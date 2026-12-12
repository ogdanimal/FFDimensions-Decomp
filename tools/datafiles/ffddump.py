#!/usr/bin/env python3 -I
"""Read-only dump helper for the extracted main.obb (tools/obb-extract.py). Prints tables; writes nothing.
Usage: python3 -I ffddump.py <obb dir> <cmd> [args]
  groups                      file inventory by name pattern (count, bytes)
  items [lo hi]               boot_data item records (JP name + body hex) with the English name from system_message
  monsters [lo hi]            boot_data monster records (JP name, body hex) + English name
  strings <section> [lo hi]   system_message.dat section (0..14), all six languages of each entry
  msg <scenario> [lo hi]      msg<N>.dat entries (text, speaker) in the six languages
  layout [lo hi]              layout.dat 14-byte records
  maps <scenario>             mpkh<N>.dat: groups, map ids, blob sizes
Language order in every table: ja, en, fr, zh-Hans, zh-Hant, ko."""
import sys, os, re, struct, collections
LANG = ['ja', 'en', 'fr', 'zh-Hans', 'zh-Hant', 'ko']

def rd(d, n): return open(os.path.join(d, n), 'rb').read()

def string_table(b, per, p=2, count=None):
    """u16 BE count; per entry: 6 languages x per strings (u16 BE length, UTF-8, NUL)."""
    cnt = struct.unpack('>H', b[:2])[0]; ents = []
    for _ in range(cnt):
        e = []
        for _l in range(6):
            row = []
            for _k in range(per):
                L = struct.unpack('>H', b[p:p+2])[0]; row.append(b[p+2:p+2+L].decode('utf8')); p += 3 + L
            e.append(row)
        ents.append(e)
    return ents, p

def sysmsg(d, i, per):
    b = rd(d, 'system_message.dat')
    o = list(struct.unpack('<15I', b[4:64])) + [len(b)]
    return string_table(b[o[i]:o[i+1]], per)[0]

def boot_sections(d):
    b = rd(d, 'boot_data.dat'); o = struct.unpack('<16I', b[4:68])
    return lambda i: b[o[i]:o[i+1]]

def sjis_recs(s, body):
    """u16 BE count; each: [u8 len + SJIS string] x2, then `body` fixed bytes (items, magic, passives, commands, jobs)."""
    n = struct.unpack('>H', s[:2])[0]; p = 2; out = []
    for _ in range(n):
        st = []
        for _s in range(2):
            l = s[p]; st.append(s[p+1:p+1+l].decode('sjis', 'replace')); p += 1 + l
        out.append((st, s[p:p+body])); p += body
    return out

def monster_recs(s):
    n = struct.unpack('>H', s[:2])[0]; p = 2; out = []
    for _ in range(n):
        if s[p] == 0xff: p += 1; out.append(None); continue
        l = s[p]; name = s[p+1:p+1+l].decode('sjis', 'replace'); p += 1 + l
        out.append((name, s[p:p+64])); p += 64
    return out

def rng(a, n):
    lo = int(a[0]) if a else 0; hi = int(a[1]) if len(a) > 1 else lo + 20 if a else n
    return range(lo, min(hi, n))

def main():
    d, cmd, a = sys.argv[1], sys.argv[2], sys.argv[3:]
    if cmd == 'groups':
        g = collections.defaultdict(lambda: [0, 0])
        for f in os.listdir(d):
            k = re.sub(r'\d+', 'N', f); g[k][0] += 1; g[k][1] += os.path.getsize(os.path.join(d, f))
        for k, v in sorted(g.items(), key=lambda x: -x[1][1]): print('%-22s %5d %11d' % (k, *v))
    elif cmd == 'items':
        r = sjis_recs(boot_sections(d)(4), 54); en = sysmsg(d, 6, 2)
        for i in rng(a, len(r)): print(i, r[i][0][0], '|', en[i][1][0], '|', r[i][1].hex(' '))
    elif cmd == 'monsters':
        r = monster_recs(boot_sections(d)(8)); en = sysmsg(d, 12, 1)
        for i in rng(a, len(r)):
            if r[i]: print(i, r[i][0], '|', en[i][1][0], '|', r[i][1].hex(' '))
    elif cmd == 'strings':
        per = {0:1,1:1,2:1,3:1,4:1,5:2,6:2,7:2,8:2,9:2,10:1,11:3,12:1,14:1}[int(a[0])]
        e = sysmsg(d, int(a[0]), per)
        for i in rng(a[1:], len(e)): print(i, e[i])
    elif cmd == 'msg':
        e = string_table(rd(d, 'msg%s.dat' % a[0]), 2)[0]
        for i in rng(a[1:], len(e)): print(i, e[i])
    elif cmd == 'layout':
        b = rd(d, 'layout.dat'); n = (len(b) - 2) // 14
        print('header count', struct.unpack('>H', b[:2])[0], 'records in file', n)
        for i in rng(a, n):
            r = b[2+14*i:16+14*i]; t = r[0]; prm = struct.unpack('>H', r[1:3])[0]
            x, y = struct.unpack('>hh', r[3:5] + r[5:7]); w, h = struct.unpack('>HH', r[9:11] + r[11:13])
            print(i, 'type', t, 'param', prm, 'x', x, 'y', y, 'srcx/y', r[7], r[8], 'w', w, 'h', h, 'flags %#x' % r[13])
    elif cmd == 'maps':
        h = rd(d, 'mpkh%s.dat' % a[0]); wc, wi, ws, g = h[4], h[5], h[6], h[7]; p = 8
        for gi in range(g):
            c = int.from_bytes(h[p:p+wc], 'big'); p += wc; off = 0
            print('group', gi, '-> mpk%s_%d.dat' % (a[0], gi), c, 'maps')
            for _ in range(c):
                i = int.from_bytes(h[p:p+wi], 'big'); s = int.from_bytes(h[p+wi:p+wi+ws], 'big'); p += wi + ws
                print('   map', i, 'offset', off, 'size', s); off += s
    else: print(__doc__)

if __name__ == '__main__': main()
