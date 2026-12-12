"""Tiny PNG reader (8-bit, non-interlaced, color types 0/2/3/4/6) for the data-file dump helper. No PIL needed."""
import struct, zlib

def decode(png):
    assert png[:8] == b'\x89PNG\r\n\x1a\n'
    p = 8; idat = b''; plte = None; trns = None
    while p < len(png):
        n, t = struct.unpack('>I4s', png[p:p+8]); body = png[p+8:p+8+n]; p += 12 + n
        if t == b'IHDR': w, h, bd, ct, _, _, il = struct.unpack('>IIBBBBB', body)
        elif t == b'PLTE': plte = body
        elif t == b'tRNS': trns = body
        elif t == b'IDAT': idat += body
    assert bd == 8 and il == 0, (bd, il)
    ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ct]
    raw = zlib.decompress(idat); st = w * ch; out = bytearray(); prev = bytearray(st); q = 0
    for _ in range(h):
        f = raw[q]; line = bytearray(raw[q+1:q+1+st]); q += 1 + st
        for i in range(st):
            a = line[i-ch] if i >= ch else 0; b = prev[i]; c = prev[i-ch] if i >= ch else 0
            if f == 1: line[i] = (line[i] + a) & 255
            elif f == 2: line[i] = (line[i] + b) & 255
            elif f == 3: line[i] = (line[i] + ((a + b) >> 1)) & 255
            elif f == 4:
                pa = abs(b - c); pb = abs(a - c); pc = abs(a + b - 2*c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        out += line; prev = line
    return w, h, ct, bytes(out), plte, trns

def encode(w, h, rgba):
    def ch(t, b): return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
    raw = b''.join(b'\0' + rgba[y*w*4:(y+1)*w*4] for y in range(h))
    return (b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
            + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b''))
