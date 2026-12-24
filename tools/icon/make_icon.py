"""Draws the Rattlebox icon: a rattlesnake seen from above, coiled into a square box.
Usage: python tools/icon/make_icon.py   Writes assets/icon/rattlebox.svg, PNG sizes and an .ico. Needs Pillow."""
import math, os
from PIL import Image, ImageDraw
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'icon'); S = 1024; K = 3
INK=(20,26,32); CREAM=(246,230,196); GOLD=(238,172,66); RUST=(190,74,42); TEAL=(28,98,98); TEALD=(18,66,70)
shapes = []  # (points, colour)
def poly(p, c): shapes.append((p, c))
def ring(cx, cy, r, n=120, sq=5):  # superellipse badge
    f = lambda v: math.copysign(abs(v)**(2/sq), v)
    return [(cx + r*f(math.cos(a)), cy + r*f(math.sin(a))) for a in (i*2*math.pi/n for i in range(n))]
poly(ring(512, 512, 504), INK); poly(ring(512, 512, 474), TEALD)

# The centre line: a square spiral with round corners, from the tail (left side) to the neck (centre).
corners = [(192,640), (192,192), (832,192), (832,832), (352,832), (352,352), (672,352), (672,592), (590,592)]
R = 72
def centre_line():
    out = [corners[0]]
    for a, b, c in zip(corners, corners[1:], corners[2:]):
        u = [(b[0]-a[0]), (b[1]-a[1])]; v = [(c[0]-b[0]), (c[1]-b[1])]
        lu, lv = math.hypot(*u), math.hypot(*v); u = (u[0]/lu, u[1]/lu); v = (v[0]/lv, v[1]/lv)
        r = min(R, lv*.8)
        o = (b[0]-u[0]*r+v[0]*r, b[1]-u[1]*r+v[1]*r)
        out += [(o[0]-v[0]*r*math.cos(t)+u[0]*r*math.sin(t), o[1]-v[1]*r*math.cos(t)+u[1]*r*math.sin(t)) for t in (i*math.pi/2/16 for i in range(17))]
    return out + [corners[-1]]
raw = centre_line(); line = [raw[0]]; step = 6
for p in raw[1:]:  # points at equal distances
    while math.dist(line[-1], p) >= step:
        q = line[-1]; d = math.dist(q, p); line.append((q[0]+(p[0]-q[0])*step/d, q[1]+(p[1]-q[1])*step/d))
N = len(line)
def frame(i):
    a, b = line[max(i-1, 0)], line[min(i+1, N-1)]; d = math.dist(a, b); return line[i], ((b[0]-a[0])/d, (b[1]-a[1])/d)
def at(i, along, side):
    (x, y), (tx, ty) = frame(i); return (x + tx*along - ty*side, y + ty*along + tx*side)
def band(half, c, a=0, b=N-1): poly([at(i, 0, half) for i in range(a, b+1)] + [at(i, 0, -half) for i in range(b, a-1, -1)], c)
band(66, INK); band(52, GOLD)
gap = 23; count = (N - 24)//gap; first = 16
for k in range(count):  # the diamond pattern of the back
    i = first + k*gap; h = 9
    if i + h >= N or i - h < 0: continue
    for size, c in ((1, CREAM), (.62, RUST)):
        n = round(h*size); poly([at(i-n, 0, 0), at(i, 0, 44*size), at(i+n, 0, 0), at(i, 0, -44*size)], c)

# The rattle: flat segments that get smaller, in the same lane as the tail.
def pill(cx, cy, w, h, c, n=48):
    f = lambda v: math.copysign(abs(v)**.6, v)
    poly([(cx + w*f(math.cos(a)), cy + h*f(math.sin(a))) for a in (i*2*math.pi/n for i in range(n))], c)
y = 660
for k in range(5):
    w = 56 - k*7; pill(192, y, w+13, 32, INK); pill(192, y, w, 19, CREAM); y += 40

# The head, seen from above, looks to the left.
def smooth(p, n=10):  # a Catmull-Rom curve through the points
    q = [p[0]] + p + [p[-1]]; out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        out += [tuple(.5*(2*b[k] + (c[k]-a[k])*t + (2*a[k]-5*b[k]+4*c[k]-d[k])*t*t + (3*b[k]-a[k]-3*c[k]+d[k])*t**3) for k in (0, 1)) for t in (m/n for m in range(n))]
    return out + [p[-1]]
def sym(p):
    p = smooth(p); return [(x, 592+v) for x, v in p] + [(x, 592-v) for x, v in reversed(p)]
poly([(490,587),(452,587),(438,572),(430,579),(443,592),(430,605),(438,612),(452,597),(490,597)], RUST)
poly(sym([(462,0),(466,30),(500,62),(546,84),(582,82),(608,68)]), INK)
poly(sym([(476,0),(480,24),(508,49),(548,70),(580,68),(612,52)]), GOLD)
poly([(512,592),(560,570),(608,592),(560,614)], CREAM); poly([(530,592),(560,578),(590,592),(560,606)], RUST)
for s in (-1, 1):
    poly([(520+13*math.cos(a), 592+s*36+11*math.sin(a)) for a in (i*math.pi/12 for i in range(24))], INK)
    poly([(516+4*math.cos(a), 592+s*37+4*math.sin(a)) for a in (i*math.pi/6 for i in range(12))], CREAM)

os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'rattlebox.svg'), 'w', newline='\n') as o:
    o.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}"><title>Rattlebox</title>\n' + ''.join('<path fill="#%02x%02x%02x" d="M%sZ"/>\n' % (*c, 'L'.join(f'{x:.1f} {y:.1f}' for x, y in p)) for p, c in shapes) + '</svg>\n')
im = Image.new('RGBA', (S*K, S*K)); dr = ImageDraw.Draw(im)
for p, c in shapes: dr.polygon([(x*K, y*K) for x, y in p], fill=c+(255,))
im = im.resize((S, S), Image.LANCZOS)
for n in (1024, 512, 256, 128, 64, 32): im.resize((n, n), Image.LANCZOS).save(os.path.join(OUT, f'rattlebox-{n}.png'))
im.save(os.path.join(OUT, 'rattlebox.ico'), sizes=[(n, n) for n in (256, 128, 64, 48, 32, 16)])
