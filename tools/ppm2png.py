# Usage: python3 ppm2png.py IN.ppm OUT.png   (binary PPM with maxval 255; standard library only)
import struct, sys, zlib
data = open(sys.argv[1], 'rb').read()
magic, size, maxval, pixels = data.split(b'\n', 3)
w, h = map(int, size.split())
assert magic == b'P6' and maxval == b'255' and len(pixels) == 3 * w * h
def chunk(kind, body):
    return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body))
rows = b''.join(b'\0' + pixels[y * w * 3:(y + 1) * w * 3] for y in range(h))
open(sys.argv[2], 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                              + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b''))
