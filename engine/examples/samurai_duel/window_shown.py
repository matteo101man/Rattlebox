# Fails unless tools/check_window.py finds the game's window and something on it.
# Usage: python3 window_shown.py tools/check_window.py LOG, where LOG has the game's "window N" line.
import re, subprocess, sys

ids = [int(line.split()[1]) for line in open(sys.argv[2], errors='replace') if re.match(r'window \d+$', line.strip())]
if not ids:
    sys.exit('window: the game printed no window')
listing = subprocess.run([sys.executable, sys.argv[1]], capture_output=True, text=True, timeout=60).stdout
for line in listing.splitlines():
    part = line.split()
    if part and part[0] == hex(ids[0]):
        mean = float(part[-1]) if part[-2] == 'mean' else 0.0
        print('window shows: %s mean %.1f' % (part[0], mean))
        sys.exit(0 if mean > 0.0 else 'window: it is black')
sys.exit('window: not found on the screen')
