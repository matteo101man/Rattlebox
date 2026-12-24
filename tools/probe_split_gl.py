# Proves the split design: process A (raw X11 socket, no libraries) owns the window; process B draws in it with EGL + OpenGL.
import socket,struct,time,os,sys,ctypes as C
W,H=int(sys.argv[1]),int(sys.argv[2])
def window():
    s=socket.socket(socket.AF_UNIX); s.connect('/tmp/.X11-unix/X0'); s.sendall(struct.pack('<BxHHHHxx',0x6c,11,0,0,0))
    def rx(n):
        b=b''
        while len(b)<n: b+=s.recv(n-len(b))
        return b
    b=rx(struct.unpack('<H',rx(8)[6:8])[0]*4); rid=struct.unpack('<I',b[4:8])[0]; vl=struct.unpack('<H',b[16:18])[0]
    o=32+(vl+3)//4*4+b[21]*8; root=struct.unpack('<I',b[o:o+4])[0]; vis=struct.unpack('<I',b[o+32:o+36])[0]; win=rid|1
    s.sendall(struct.pack('<BBHIIhhHHHHIII',1,24,9,win,root,0,0,W,H,0,1,vis,2,0)+struct.pack('<BxHI',8,2,win)+struct.pack('<BxH',43,1)); rx(32)
    return s,win
r,w=os.pipe()
pid=os.fork()
if pid:
    s,win=window(); os.write(w,struct.pack('<I',win)); _,st=os.waitpid(pid,0); sys.exit(st>>8)
win=struct.unpack('<I',os.read(r,4))[0]
E=C.CDLL('libEGL.so.1'); G=C.CDLL('libOpenGL.so.0'); P=C.c_void_p
for f in('eglGetDisplay','eglCreateWindowSurface','eglCreateContext'): getattr(E,f).restype=P
E.eglGetDisplay.argtypes=[P]; d=P(E.eglGetDisplay(None)); a,b=C.c_int(),C.c_int()
assert E.eglInitialize(d,C.byref(a),C.byref(b)); assert E.eglBindAPI(0x30A2)
at=(C.c_int*13)(0x3024,8,0x3023,8,0x3022,8,0x3025,24,0x3040,8,0x3033,4,0x3038); cfg,n=P(),C.c_int()
assert E.eglChooseConfig(d,at,C.byref(cfg),1,C.byref(n)) and n.value,'no config'
E.eglCreateWindowSurface.argtypes=[P,P,C.c_ulong,P]; sf=P(E.eglCreateWindowSurface(d,cfg,win,None)); assert sf.value,hex(E.eglGetError())
E.eglCreateContext.argtypes=[P,P,P,P]; cx=P(E.eglCreateContext(d,cfg,None,(C.c_int*7)(0x3098,4,0x30FB,6,0x30FD,1,0x3038))); assert cx.value,hex(E.eglGetError())
assert E.eglMakeCurrent(d,sf,sf,cx); G.glGetString.restype=C.c_char_p
print('EGL %d.%d | %s | %s'%(a.value,b.value,G.glGetString(0x1F01).decode(),G.glGetString(0x1F02).decode()))
E.eglSwapInterval(d,0); G.glClearColor.argtypes=[C.c_float]*4
ts=[]; t0=time.time(); i=0
while time.time()-t0<5:
    t=time.time(); G.glClearColor(i%60/60,.2,.4,1); G.glClear(0x4100); E.eglSwapBuffers(d,sf); ts.append(time.time()-t); i+=1
ts.sort(); print('%dx%d: %.0f fps, median %.2f ms, p99 %.2f ms, GL error %d'%(W,H,i/5,ts[i//2]*1e3,ts[int(i*.99)]*1e3,G.glGetError()))
