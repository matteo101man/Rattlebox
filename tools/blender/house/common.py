"""Shared paths, lightmap encoding and a dependency-free PNG reader/writer."""
import os, struct, zlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "house")
WORK = os.path.join(HERE, "_build")
TEXDIR = os.path.join(WORK, "textures")
PREVIEW = os.path.join(OUT, "preview")
for _d in (OUT, WORK, TEXDIR, PREVIEW):
    os.makedirs(_d, exist_ok=True)

# lm_byte/255 = (L / LM_RANGE) ** (1/LM_GAMMA). L is linear indirect light only:
# outgoing = albedo_linear * (1 - metallic) * L  (+ real-time direct light)
LM_GAMMA = 2.2
LM_RANGE = 4.0
THREADS = 4


def write_png(path, rgb):
    """rgb: uint8 array (h, w, 3), row 0 = top."""
    h, w, _ = rgb.shape
    a = rgb.astype(np.int16)
    # "Sub"/"Up" filtering: pick Up, compresses smooth images far better than none
    up = a.copy()
    up[1:] -= a[:-1]
    up = (up & 255).astype(np.uint8).reshape(h, w * 3)
    raw = np.empty((h, w * 3 + 1), np.uint8)
    raw[:, 0] = 2
    raw[:, 1:] = up

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)))
        f.write(chunk(b"IDAT", zlib.compress(raw.tobytes(), 6)))
        f.write(chunk(b"IEND", b""))
