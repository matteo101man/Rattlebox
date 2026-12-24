import ctypes as C, sys, time, subprocess, os
w,h=int(sys.argv[2]),int(sys.argv[3]); P=C.c_void_p; U=C.c_ulong
X=C.CDLL('libX11.so.6'); X.XOpenDisplay.restype=P; X.XDefaultRootWindow.argtypes=[P]; X.XDefaultRootWindow.restype=U
X.XCreateSimpleWindow.argtypes=[P,U,C.c_int,C.c_int,C.c_uint,C.c_uint,C.c_uint,U,U]; X.XCreateSimpleWindow.restype=U
X.XMapWindow.argtypes=[P,U]; X.XSync.argtypes=[P,C.c_int]; X.XDefaultScreen.argtypes=[P]
def mk():
    d=X.XOpenDisplay(None); win=X.XCreateSimpleWindow(d,X.XDefaultRootWindow(d),0,0,w,h,0,0,0); X.XMapWindow(d,win); X.XSync(d,0); return d,win
if sys.argv[1]=='child': d,win=mk(); print(win,flush=True); time.sleep(11); sys.exit()
if sys.argv[1]=='own': d,win=mk()
else: p=subprocess.Popen([sys.executable,__file__,'child',str(w),str(h)],stdout=subprocess.PIPE,text=True); win=int(p.stdout.readline()); d=X.XOpenDisplay(None)
time.sleep(1); L=C.CDLL('libGLX.so.0'); G=C.CDLL('libOpenGL.so.0')
L.glXChooseFBConfig.argtypes=[P,C.c_int,P,P]; L.glXChooseFBConfig.restype=C.POINTER(P); L.glXGetFBConfigAttrib.argtypes=[P,P,C.c_int,P]
L.glXCreateNewContext.argtypes=[P,P,C.c_int,P,C.c_int]; L.glXCreateNewContext.restype=P
L.glXCreateWindow.argtypes=[P,P,U,P]; L.glXCreateWindow.restype=U
L.glXMakeContextCurrent.argtypes=[P,U,U,P]; L.glXSwapBuffers.argtypes=[P,U]
at=(C.c_int*13)(0x8010,1,0x8012,1,8,8,9,8,10,8,5,1,0); n=C.c_int(); f=L.glXChooseFBConfig(d,X.XDefaultScreen(d),at,C.byref(n)); v=C.c_int()
L.glXGetFBConfigAttrib(d,f[0],0x800B,C.byref(v)); print('configs',n.value,'visual',hex(v.value))
g=L.glXCreateWindow(d,f[0],win,None); c=L.glXCreateNewContext(d,f[0],0x8014,None,1); print('current',L.glXMakeContextCurrent(d,g,g,c))
G.glGetString.restype=C.c_char_p; print(G.glGetString(0x1F01),G.glGetString(0x1F02))
L.glXGetProcAddressARB.restype=P; L.glXGetProcAddressARB.argtypes=[C.c_char_p]
for nm,ty,ar in((b'glXSwapIntervalEXT',C.CFUNCTYPE(None,P,U,C.c_int),(d,g,0)),(b'glXSwapIntervalMESA',C.CFUNCTYPE(C.c_int,C.c_int),(0,))):
    a=L.glXGetProcAddressARB(nm)
    if a: ty(a)(*ar)
G.glClearColor.argtypes=[C.c_float]*4; t=time.time(); ts=[]
while time.time()-t<7: a=time.time(); G.glClearColor(.8,.4,.2,1); G.glClear(0x4000); L.glXSwapBuffers(d,g); ts.append(time.time()-a)
G.glFinish(); T=time.time()-t; ts.sort(); print('fps %.0f median %.2f ms p99 %.2f ms'%(len(ts)/T,ts[len(ts)//2]*1e3,ts[int(len(ts)*.99)]*1e3),flush=True); os._exit(0)
