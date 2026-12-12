"""FFD image containers. Usage: python3 -I ffdimg.py <ICP/INP .dat file> <out.png>
ICP\\x<flags>: u16 LE contentW, contentH, texW, texH, then a PNG whose pixels' (B,G,R) bytes, in order, are
[1024-byte RGBA palette][texW*texH 8-bit indices] (first palette entry's bytes are a channel-order marker).
INP\\x<flags>: a plain PNG after 4 bytes. Anything else: a bare PNG (or not an image)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pngmini

def load(d):
    """returns (kind, flags, contentW, contentH, texW, texH, rgba bytes of texW*texH) or None"""
    if d[:3] == b'INP':
        w, h, ct, px, pl, tr = pngmini.decode(d[4:])
        assert ct == 6
        return ('INP', d[3], w, h, w, h, px)
    if d[:3] == b'ICP':
        cw, ch, tw, th = [int.from_bytes(d[4+2*i:6+2*i], 'little') for i in range(4)]
        w, h, ct, px, pl, tr = pngmini.decode(d[12:])
        pay = bytearray()
        for i in range(w*h):
            q = px[i*4:i*4+4]; pay += bytes((q[2], q[1], q[0]))
        pal = pay[:1024]; pal[0:4] = b'\0\0\0\0'; idx = pay[1024:1024+tw*th]
        out = bytearray()
        for v in idx: out += pal[v*4:v*4+4]
        return ('ICP', d[3], cw, ch, tw, th, bytes(out))
    if d[:4] == b'\x89PNG':
        w, h, ct, px, pl, tr = pngmini.decode(d)
        return ('PNG', 0, w, h, w, h, px) if ct == 6 else None
    return None

if __name__ == '__main__':
    r = load(open(sys.argv[1], 'rb').read())
    k, f, cw, ch, tw, th, rgba = r
    print(k, 'flags', f, 'content', cw, ch, 'texture', tw, th)
    if len(sys.argv) > 2: open(sys.argv[2], 'wb').write(pngmini.encode(tw, th, rgba))
