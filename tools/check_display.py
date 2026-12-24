# Reads the frame counter that `rb_gpu_host --counter` draws at the top, middle and bottom of a window, over
# and over through X11. One read with different numbers is a torn frame.
#   python3 tools/check_display.py WINDOW_ID SECONDS
# Prints the reads, the torn reads and the new frames seen in each second. Fails on a torn read, or if no
# counter is ever seen.
import ctypes as C, sys, time

X = C.CDLL('libX11.so.6')
X.XOpenDisplay.restype = C.c_void_p
class Image(C.Structure):
    _fields_ = [('w', C.c_int), ('h', C.c_int), ('xo', C.c_int), ('fmt', C.c_int), ('data', C.c_void_p),
                ('bo', C.c_int), ('unit', C.c_int), ('bbo', C.c_int), ('pad', C.c_int), ('depth', C.c_int),
                ('bpl', C.c_int), ('bpp', C.c_int)]
X.XGetImage.restype = C.POINTER(Image)
X.XGetImage.argtypes = [C.c_void_p, C.c_ulong, C.c_int, C.c_int, C.c_uint, C.c_uint, C.c_ulong, C.c_int]
X.XGetGeometry.argtypes = [C.c_void_p, C.c_ulong] + [C.c_void_p] * 7
X.XDestroyImage.argtypes = [C.c_void_p]

display = X.XOpenDisplay(None)
window = int(sys.argv[1], 16)
seconds = float(sys.argv[2])
root, x, y = C.c_ulong(), C.c_int(), C.c_int()
w, h, border, depth = C.c_uint(), C.c_uint(), C.c_uint(), C.c_uint()
X.XGetGeometry(display, window, C.byref(root), C.byref(x), C.byref(y), C.byref(w), C.byref(h), C.byref(border), C.byref(depth))
height = h.value
WIDE, SIDE = 18 * 16, 16

def number(data, bpl, top):
    """The counter whose blocks start at row `top`, or None."""
    row = data + (top + 8) * bpl
    def pixel(block):
        b = C.string_at(row + (block * SIDE + 8) * 4, 3)
        return b[2], b[1], b[0]
    r, g, b = pixel(0)
    if not (r > 200 and g < 60 and b > 200):
        return None
    r, g, b = pixel(17)
    if not (r < 60 and g > 200 and b < 60):
        return None
    return sum(1 << bit for bit in range(16) if pixel(bit + 1)[0] > 127)

reads = torn = unmarked = 0
seen = []
start = time.time()
while time.time() - start < seconds:
    image = X.XGetImage(display, window, 0, 0, WIDE, height, 0xffffffff, 2)
    if not image:
        break
    i = image[0]
    found = [number(i.data, i.bpl, top) for top in (0, height // 2, height - SIDE)]
    X.XDestroyImage(image)
    if None in found:
        unmarked += 1
    else:
        reads += 1
        if len(set(found)) > 1:
            torn += 1
        seen.append((int(time.time() - start), found[0]))
    time.sleep(0.002)
each = [len({n for s, n in seen if s == second}) for second in range(int(seconds))]
print('reads %d, torn %d, without a counter %d, new frames each second %s' % (reads, torn, unmarked, each))
sys.exit(0 if reads and not torn else 1)
