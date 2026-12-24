# Drives the running game from outside with synthetic X11 key and button events, and checks its --dump lines.
# Usage (in WSL, after rattlebox.sh has built): python3 input_test.py LOG SETTINGS, where the game was started
# with `--dump --title "Rattlebox test" --settings SETTINGS` and writes to LOG. test_input.sh does both.
import os, socket, struct, subprocess, sys, time

LOG, SETTINGS = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
s = socket.socket(socket.AF_UNIX)
s.connect('/tmp/.X11-unix/X0')

def rx(n):
    b = b''
    while len(b) < n:
        d = s.recv(n - len(b))
        assert d
        b += d
    return b

s.sendall(struct.pack('<BxHHHHxx', 0x6c, 11, 0, 0, 0))
setup = rx(struct.unpack('<H', rx(8)[6:8])[0] * 4)
vendor = struct.unpack('<H', setup[16:18])[0]
first_key, last_key = setup[26], setup[27]
root = struct.unpack('<I', setup[32 + (vendor + 3) // 4 * 4 + setup[21] * 8:][:4])[0]

def reply():
    while True:
        h = rx(32)
        if h[0] == 0:
            return None
        if h[0] == 1:
            return h + rx(struct.unpack('<I', h[4:8])[0] * 4)

# The keycode of each keysym.
s.sendall(struct.pack('<BxHBBxx', 101, 2, first_key, last_key - first_key + 1))
r = reply()
per = r[1]
table = struct.unpack('<%dI' % (len(r[32:]) // 4), r[32:])
codes = {}
for i in range(last_key - first_key + 1):
    for sym in table[i * per:(i + 1) * per]:
        codes.setdefault(sym, first_key + i)

def atom(name):
    n = name.encode()
    p = -len(n) % 4
    s.sendall(struct.pack('<BBHHxx', 16, 0, 2 + (len(n) + p) // 4, len(n)) + n + b'\0' * p)
    return struct.unpack('<I', reply()[8:12])[0]

def find(window):
    s.sendall(struct.pack('<BxHIIIII', 20, 6, window, 39, 0, 0, 64))
    r = reply()
    if r and r[32:32 + struct.unpack('<I', r[16:20])[0]] == b'Rattlebox test':
        return window
    s.sendall(struct.pack('<BxHI', 15, 2, window))
    r = reply()
    if r:
        n = struct.unpack('<H', r[16:18])[0]
        for k in struct.unpack('<%dI' % n, r[32:32 + 4 * n]):
            found = find(k)
            if found:
                return found

def states():
    out = []
    for line in open(LOG, errors='replace'):
        if line.startswith('state ') and line.endswith('\n'):
            out.append(dict(part.split('=', 1) for part in line.split()[1:]))
    return out

def wait(what, test, seconds=8.0, since=0):
    end = time.time() + seconds
    while time.time() < end:
        for state in states()[since:]:
            if test(state):
                return state
        time.sleep(0.05)
    return None

BEGIN = (int(os.environ.get('BEGIN_X', '262')), int(os.environ.get('BEGIN_Y', '429')))
window = None
for _ in range(1200):
    window = find(root)
    if window and states():
        break
    time.sleep(0.05)
assert window and states(), 'no window, or the game prints no state'

def send(kind, detail, mask, x=800, y=450):
    event = struct.pack('<BBHIIIIhhhhHBx', kind, detail, 0, 0, root, window, 0, x, y, x, y, 0, 1)
    s.sendall(struct.pack('<BBHII', 25, 0, 11, window, mask) + event)
    s.sendall(struct.pack('<BxH', 43, 1))
    reply()

def down(sym):
    send(2, codes[sym], 1)

def up(sym):
    send(3, codes[sym], 2)

def tap(sym):
    down(sym)
    time.sleep(0.06)
    up(sym)

def click(button, x=800, y=450, held=0.06):
    send(6, 0, 0x40, x, y)
    time.sleep(0.1)
    send(4, button, 4, x, y)
    time.sleep(held)
    send(5, button, 8, x, y)

failed = []

def check(name, ok):
    print('%-44s %s' % (name, 'ok' if ok else 'FAILED'))
    if not ok:
        failed.append(name)

def expect(name, act, test, tries=4, seconds=1.5):
    for _ in range(tries):
        mark = len(states())
        act()
        if wait(name, test, seconds, mark):
            check(name, True)
            return
    seen = []
    for state in states()[mark:]:
        now = state['screen'] + '/' + state.get('action', '')
        if not seen or seen[-1] != now:
            seen.append(now)
    print('    states after the last try:', ' '.join(seen[:12]) or 'none')
    check(name, False)

def shown(name):
    r = subprocess.run([sys.executable, os.path.join(HERE, 'window_shown.py'),
                        os.path.join(HERE, '../../../tools/check_window.py'), LOG], capture_output=True, text=True)
    print('    ' + (r.stdout + r.stderr).strip())
    check(name, r.returncode == 0)

def setting(key):
    try:
        for line in open(SETTINGS):
            if line.startswith(key) and '=' in line and line.split('=')[0].strip() == key:
                return line.split('=', 1)[1].strip()
    except OSError:
        pass
    return None

ESC, RETURN, DOWN, SPACE, TAB, F11 = 0xff1b, 0xff0d, 0xff54, 0x20, 0xff09, 0xffc8
W, S, E, F, R = 0x77, 0x73, 0x65, 0x66, 0x72

check('the title is shown', wait('title', lambda x: x['screen'] == 'Title', 30) is not None)
time.sleep(1.5)
shown('the window shows the title')
# "Begin the duel" has the focus from the start: three downs reach the settings.
def to_settings():
    for _ in range(3):
        tap(DOWN)
        time.sleep(0.15)
    tap(RETURN)

expect('keyboard: the arrows and enter open the settings', to_settings, lambda x: x['screen'] == 'Settings', tries=1)
time.sleep(0.5)
# Six downs from none: master, music, effects, rival, look speed, blood.
for _ in range(6):
    tap(DOWN)
    time.sleep(0.15)
tap(RETURN)
time.sleep(0.5)
check('a changed setting is written to the file', setting('blood') == 'true')
tap(RETURN)
time.sleep(0.5)
check('and written again when changed back', setting('blood') == 'false')
expect('keyboard: escape goes back to the title', lambda: tap(ESC), lambda x: x['screen'] == 'Title')
time.sleep(0.8)
expect('mouse: a click on "Begin the duel" starts', lambda: click(1, *BEGIN), lambda x: x['screen'] == 'Duel')
time.sleep(4.0)
shown('the window shows the duel')

def fighting():
    # A new round or match may be needed if the rival has won.
    now = states()[-1]
    # The desktop is shared: another window that takes the focus pauses the game, as it should.
    if now['screen'] == 'Paused':
        tap(ESC)
        time.sleep(0.5)
        now = states()[-1]
    if now['screen'] in ('Victory', 'Defeat'):
        tap(RETURN)
        time.sleep(3.0)

def moved(key, name):
    for _ in range(3):
        fighting()
        before = states()[-1]
        down(key)
        time.sleep(0.8)
        up(key)
        time.sleep(0.2)
        after = states()[-1]
        far = ((float(after['x']) - float(before['x'])) ** 2 + (float(after['z']) - float(before['z'])) ** 2) ** 0.5
        if far > 0.4:
            check(name + ' (%.2f m)' % far, True)
            return
        time.sleep(1.0)
    check(name, False)

# A new round starts with the sword sheathed: the step away works so too, and leaves it there.
expect('space steps away with the sword sheathed', lambda: (fighting(), tap(SPACE)),
       lambda x: x['action'] == 'dodge' and x['sword'] == 'false')
time.sleep(1.0)
moved(S, 'S walks')
moved(W, 'W walks')
expect('left click cuts', lambda: (fighting(), click(1)), lambda x: x['action'].startswith('slash'))
time.sleep(1.2)
expect('a held left button cuts hard', lambda: (fighting(), click(1, held=0.5)), lambda x: x['action'].startswith('heavy'))
time.sleep(1.5)
expect('middle click cuts hard', lambda: (fighting(), click(2)), lambda x: x['action'].startswith('heavy'))
time.sleep(1.5)
expect('E thrusts', lambda: (fighting(), tap(E)), lambda x: x['action'] == 'thrust')
time.sleep(1.2)
expect('F kicks', lambda: (fighting(), tap(F)), lambda x: x['action'] == 'kick')
time.sleep(1.2)
def drawn():
    # A new round starts with the sword sheathed, and there is no step away until it is out.
    fighting()
    if states()[-1]['action'] == 'sheathed':
        click(3, held=0.2)
        time.sleep(1.2)

expect('space steps away with the sword drawn', lambda: (drawn(), tap(SPACE)), lambda x: x['action'] == 'dodge', tries=5)
time.sleep(1.0)
expect('the right button guards', lambda: (fighting(), click(3, held=0.6)),
       lambda x: x['action'] in ('guard', 'guard_hit', 'parry', 'lock'))
time.sleep(1.0)
expect('R sheathes', lambda: (fighting(), tap(R)), lambda x: x['action'] == 'sheathe', tries=5)
time.sleep(1.5)

fighting()
start = states()[-1]['locked']
expect('Tab lets go of the lock', lambda: tap(TAB), lambda x: x['locked'] != start)
time.sleep(0.5)

def look():
    for k in range(12):
        send(6, 0, 0x40, 600 + 30 * k, 450)
        time.sleep(0.03)

before = float(states()[-1]['view'])
look()
time.sleep(0.5)
turned = float(states()[-1]['view']) - before
check('the mouse turns the view (%.2f rad)' % turned, abs(turned) > 0.15)
expect('Tab locks again', lambda: tap(TAB), lambda x: x['locked'] == start)

def focus(kind):
    # FocusOut is event 10, FocusIn 9.
    event = struct.pack('<BBHIB23x', kind, 0, 0, window, 0)
    s.sendall(struct.pack('<BBHII', 25, 0, 11, window, 0x200000) + event)
    s.sendall(struct.pack('<BxH', 43, 1))
    reply()

expect('losing the focus pauses', lambda: focus(10), lambda x: x['screen'] == 'Paused', tries=1)
focus(9)
time.sleep(0.5)
expect('escape resumes after it', lambda: tap(ESC), lambda x: x['screen'] == 'Duel')
time.sleep(0.5)

size = (states()[-1]['width'], states()[-1]['height'])
expect('F11 goes full screen', lambda: tap(F11),
       lambda x: (x['width'], x['height']) != size or setting('fullscreen') == 'true', tries=1, seconds=4)
time.sleep(2.0)
full = (states()[-1]['width'], states()[-1]['height'])
print('    window %sx%s, full screen %sx%s' % (size + full))
check('the game draws at the full screen size', full != size and int(full[0]) >= int(size[0]))
shown('the window shows full screen')
tap(F11)
time.sleep(2.0)
check('F11 goes back', setting('fullscreen') == 'false' and (states()[-1]['width'], states()[-1]['height']) == size)

fighting()
expect('escape pauses', lambda: tap(ESC), lambda x: x['screen'] == 'Paused')
time.sleep(0.4)
before = states()[-1]
time.sleep(1.0)
after = states()[-1]
check('nothing moves while paused', all(before[k] == after[k] for k in ('x', 'z', 'action', 'health', 'rival')))
expect('escape resumes', lambda: tap(ESC), lambda x: x['screen'] == 'Duel')
time.sleep(0.5)

# Training, from the title: the rival stands where it is and nobody falls.
expect('escape pauses again', lambda: tap(ESC), lambda x: x['screen'] == 'Paused')
time.sleep(0.5)
# "Return" has the focus: down, down (again, moves), down (settings), down (leave).
for _ in range(4):
    tap(DOWN)
    time.sleep(0.15)
expect('"Leave the house" returns to the title', lambda: tap(RETURN), lambda x: x['screen'] == 'Title', tries=1)
time.sleep(1.0)
tap(DOWN)
time.sleep(0.2)
expect('"Training" starts a practice match', lambda: tap(RETURN),
       lambda x: x['screen'] == 'Duel' and x['training'] == 'true', tries=1, seconds=4)
time.sleep(4.0)
first = states()[-1]
time.sleep(3.0)
last = states()[-1]
check('the training rival stands', abs(float(last['apart']) - float(first['apart'])) < 0.05
      and last['rival_action'] == 'sheathed' and last['health'] == '100')

# The close button.
event = struct.pack('<BBHIIIIIII', 33, 32, 0, window, atom('WM_PROTOCOLS'), atom('WM_DELETE_WINDOW'), 0, 0, 0, 0)
s.sendall(struct.pack('<BBHII', 25, 0, 11, window, 0) + event)
s.sendall(struct.pack('<BxH', 43, 1))
reply()
print('failed:', len(failed))
sys.exit(1 if failed else 0)
