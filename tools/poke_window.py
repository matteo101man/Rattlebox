# Tests the input path of a Rattlebox window from outside: finds it by title and sends it a synthetic event.
# Usage: python3 poke_window.py TITLE escape|close
import socket, struct, sys, time
s = socket.socket(socket.AF_UNIX); s.connect('/tmp/.X11-unix/X0')
def rx(n):
    b = b''
    while len(b) < n:
        d = s.recv(n - len(b)); assert d; b += d
    return b
s.sendall(struct.pack('<BxHHHHxx', 0x6c, 11, 0, 0, 0))
b = rx(struct.unpack('<H', rx(8)[6:8])[0] * 4)
vl = struct.unpack('<H', b[16:18])[0]
root = struct.unpack('<I', b[32 + (vl + 3) // 4 * 4 + b[21] * 8:][:4])[0]
def reply():
    while True:
        h = rx(32)
        if h[0] == 0: return None
        if h[0] == 1: return h + rx(struct.unpack('<I', h[4:8])[0] * 4)
def atom(name):
    n = name.encode(); p = -len(n) % 4
    s.sendall(struct.pack('<BBHHxx', 16, 0, 2 + (len(n) + p) // 4, len(n)) + n + b'\0' * p)
    return struct.unpack('<I', reply()[8:12])[0]
def find(window):
    s.sendall(struct.pack('<BxHIIIII', 20, 6, window, 39, 0, 0, 64))
    r = reply()
    if r and r[32:32 + struct.unpack('<I', r[16:20])[0]] == sys.argv[1].encode(): return window
    s.sendall(struct.pack('<BxHI', 15, 2, window))
    r = reply()
    if r:
        for k in struct.unpack('<%dI' % struct.unpack('<H', r[16:18])[0], r[32:32 + 4 * struct.unpack('<H', r[16:18])[0]]):
            found = find(k)
            if found: return found
for _ in range(100):
    window = find(root)
    if window: break
    time.sleep(0.05)
assert window, 'window not found'
if sys.argv[2] == 'escape':
    event, mask = struct.pack('<BBHIIIIhhhhHBx', 2, 9, 0, 0, root, window, 0, 0, 0, 0, 0, 0, 1), 1
else:
    event, mask = struct.pack('<BBHIIIIIII', 33, 32, 0, window, atom('WM_PROTOCOLS'), atom('WM_DELETE_WINDOW'), 0, 0, 0, 0), 0
s.sendall(struct.pack('<BBHII', 25, 0, 11, window, mask) + event)
s.sendall(struct.pack('<BxH', 43, 1)); reply()
print('sent', sys.argv[2], 'to window 0x%x' % window)
