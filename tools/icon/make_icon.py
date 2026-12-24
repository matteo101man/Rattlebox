"""Draws the Rattlebox icon: an open isometric crate with a rattlesnake tail (the rattle) rising from it.
Usage: python tools/icon/make_icon.py   Writes assets/icon/rattlebox.svg, PNG sizes and an .ico. Needs Pillow."""
import math, os
from PIL import Image, ImageDraw
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'icon'); S = 1024; K = 3
shapes = []  # (points, colour)
def poly(p, c): shapes.append((p, c))
def mix(a, b, t): return tuple(round(x + (y - x) * t) for x, y in zip(a, b))
INK=(24,20,28); CREAM=(244,226,190); GOLD=(236,168,62); RUST=(196,78,44); DEEP=(120,40,34); TEAL=(38,120,116); TEALD=(22,78,82); TEALL=(74,164,150)
def ring(cx, cy, r, n=96, sq=4.6):  # superellipse badge
    return [(cx + r*math.copysign(abs(math.cos(a))**(2/sq), math.cos(a)), cy + r*math.copysign(abs(math.sin(a))**(2/sq), math.sin(a))) for a in (i*2*math.pi/n for i in range(n))]
poly(ring(512,512,500), INK); poly(ring(512,512,470), (44,34,48))
# crate: back faces (inside), then tail, then front faces
cx, cy, w, h, d = 512, 590, 300, 150, 205
T,R,B,L = (cx,cy-h),(cx+w,cy),(cx,cy+h),(cx-w,cy)
poly([L,T,R,B], (14,40,44)); poly([L,T,(cx,cy+30),(cx-w+60,cy+30)], (18,56,60)); poly([T,R,(cx+w-60,cy+30),(cx,cy+30)], (12,46,50))
def tail(t):  # centre line of the snake tail, bottom to top
    return (500 + 78*math.sin(t*5.2-0.5)*(1-t*0.2), 830 - 470*t)
pts=[tail(i/60) for i in range(61)]
def strip(scale, col, a=0, b=60, off=0):
    l,r=[],[]
    for i in range(a,b+1):
        x,y=pts[i]; x2,y2=pts[min(i+1,60)]; x1,y1=pts[max(i-1,0)]; n=math.hypot(x2-x1,y2-y1); nx,ny=-(y2-y1)/n,(x2-x1)/n
        hw=(84-32*i/60)*scale; l.append((x+nx*(hw+off),y+ny*(hw+off))); r.append((x-nx*(hw-off),y-ny*(hw-off)))
    poly(l+r[::-1], col)
strip(1.16, INK); strip(1, GOLD); strip(.55, CREAM, off=-14)
for i in range(4,58,9): strip(1, RUST, i, i+4); strip(.62, DEEP, i+1, i+3)
# the rattle: stacked segments, tilted
bx,by=pts[60]; ang=-0.30; ca,sa=math.cos(ang),math.sin(ang)
def loc(u,v): return (bx+u*ca-v*sa, by+u*sa+v*ca)
for k in range(6):
    v=-14-k*42; rw=78-k*8.5; rh=33
    e=lambda g,vo=0:[loc(math.copysign(abs(math.cos(a))**.7,math.cos(a))*(rw+g), v+vo+math.sin(a)*(rh+g)) for a in (i*2*math.pi/40 for i in range(40))]
    poly(e(13), INK); poly(e(0), mix(CREAM,GOLD,.25+k*.09)); poly([loc(u,v+q) for u,q in ((-rw*.72,4),(rw*.72,4),(rw*.6,17),(-rw*.6,17))], mix(GOLD,RUST,.45))
tipv=-14-6*42; poly([loc(math.cos(a)*30, tipv+8+math.sin(a)*26) for a in (i*2*math.pi/30 for i in range(30))], INK); poly([loc(math.cos(a)*18, tipv+10+math.sin(a)*15) for a in (i*2*math.pi/30 for i in range(30))], CREAM)
# front faces with bevelled planks
def face(a,b,base,hi,lo):
    dn=lambda p,q:(p[0],p[1]+q); poly([dn(a,-14),dn(b,-14),dn(b,d+14),dn(a,d+14)], INK); poly([a,b,dn(b,d),dn(a,d)], base)
    at=lambda s,q:(a[0]+(b[0]-a[0])*s, a[1]+(b[1]-a[1])*s+q)
    poly([at(0,0),at(1,0),at(1,34),at(0,34)], hi); poly([at(0,d-34),at(1,d-34),at(1,d),at(0,d)], lo)
    poly([at(0,34),at(.12,34),at(.12,d-34),at(0,d-34)], hi); poly([at(.88,34),at(1,34),at(1,d-34),at(.88,d-34)], lo)
    return at
f=face(L,B,TEAL,TEALL,TEALD); g=face(B,R,mix(TEAL,INK,.3),TEAL,mix(TEALD,INK,.35))
for at,c in ((f,CREAM),(g,GOLD)):  # snake-scale diamond
    m=d/2; poly([at(.5,m-58),at(.72,m),at(.5,m+58),at(.28,m)], INK); poly([at(.5,m-38),at(.645,m),at(.5,m+38),at(.355,m)], c); poly([at(.5,m-16),at(.56,m),at(.5,m+16),at(.44,m)], RUST)
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT,'rattlebox.svg'),'w') as o:
    o.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}"><title>Rattlebox</title>\n' + ''.join('<path fill="#%02x%02x%02x" d="M%sZ"/>\n' % (*c, 'L'.join(f'{x:.1f} {y:.1f}' for x,y in p)) for p,c in shapes) + '</svg>\n')
im=Image.new('RGBA',(S*K,S*K)); dr=ImageDraw.Draw(im)
for p,c in shapes: dr.polygon([(x*K,y*K) for x,y in p], fill=c+(255,))
im=im.resize((S,S), Image.LANCZOS)
for n in (1024,512,256,128,64,32): im.resize((n,n), Image.LANCZOS).save(os.path.join(OUT,f'rattlebox-{n}.png'))
im.save(os.path.join(OUT,'rattlebox.ico'), sizes=[(n,n) for n in (256,128,64,48,32,16)])
