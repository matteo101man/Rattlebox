# Prints each visible X11 window with its size and mean brightness. A game window with mean 0.0 is black: nothing is shown.
import ctypes as C
X=C.CDLL('libX11.so.6'); X.XOpenDisplay.restype=C.c_void_p
class I(C.Structure): _fields_=[('w',C.c_int),('h',C.c_int),('xo',C.c_int),('fmt',C.c_int),('data',C.c_void_p),('bo',C.c_int),('unit',C.c_int),('bbo',C.c_int),('pad',C.c_int),('depth',C.c_int),('bpl',C.c_int),('bpp',C.c_int)]
X.XGetImage.restype=C.POINTER(I); X.XGetImage.argtypes=[C.c_void_p,C.c_ulong,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_ulong,C.c_int]
X.XDefaultRootWindow.argtypes=[C.c_void_p]; X.XDefaultRootWindow.restype=C.c_ulong
X.XQueryTree.argtypes=[C.c_void_p,C.c_ulong,C.POINTER(C.c_ulong),C.POINTER(C.c_ulong),C.POINTER(C.POINTER(C.c_ulong)),C.POINTER(C.c_uint)]
class A(C.Structure): _fields_=[('x',C.c_int),('y',C.c_int),('w',C.c_int),('h',C.c_int),('bw',C.c_int),('depth',C.c_int),('visual',C.c_void_p),('root',C.c_ulong),('cls',C.c_int),('p',C.c_int*3),('l1',C.c_ulong),('l2',C.c_ulong),('su',C.c_int),('cm',C.c_ulong),('ci',C.c_int),('map',C.c_int),('m',C.c_long*3),('ov',C.c_int),('s',C.c_void_p),('extra',C.c_long*8)]
X.XGetWindowAttributes.argtypes=[C.c_void_p,C.c_ulong,C.POINTER(A)]
H=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p)(lambda d,e:0); X.XSetErrorHandler(H)
d=X.XOpenDisplay(None); root=X.XDefaultRootWindow(d)
def walk(w,k):
    a=A()
    if not X.XGetWindowAttributes(d,w,C.byref(a)): return
    if w!=root and a.w>100 and a.map==2 and a.cls==1:
        im=X.XGetImage(d,w,0,0,a.w,a.h,0xffffffff,2); m='unreadable'
        if im:
            i=im[0]; b=C.string_at(i.data,i.bpl*i.h); v=[b[y*i.bpl+x*4+c] for y in range(5,i.h,37) for x in range(5,i.w,41) for c in(0,1,2)]; m='mean %.1f'%(sum(v)/len(v))
        print(' '*k,hex(w),'%dx%d at %d,%d depth %d'%(a.w,a.h,a.x,a.y,a.depth),m)
    r=C.c_ulong();p=C.c_ulong();c=C.POINTER(C.c_ulong)();n=C.c_uint()
    if X.XQueryTree(d,w,r,p,c,n):
        for j in range(n.value): walk(c[j],k+2)
walk(root,0)
