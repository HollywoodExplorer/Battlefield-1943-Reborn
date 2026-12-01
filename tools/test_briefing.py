"""Checks for "Two ways to play" (bf/src/game_menu_briefing.inc): the voice-over and pictures are there, the recording is
as long as the page's times say, the lines and the timed items are in order and inside the recording, and every line
shown has its five translations.

    python -X utf8 tools/test_briefing.py
"""
import json
import os
import re
import sys
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'bf', 'src', 'game_menu_briefing.inc')
DATA = os.path.join(ROOT, 'bf', 'data', 'briefing')
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what)
    if not ok:
        fails.append(what)


src = open(SRC, encoding='utf-8').read()
length = float(re.search(r'kBriefLength = ([0-9.]+)f', src).group(1))

# the files
for name in ('two_ways_to_play.wav', 'spot_classic.jpg', 'spot_night.jpg', 'spot_dawn.jpg', 'spot_storm.jpg'):
    check(os.path.isfile(os.path.join(DATA, name)), f'data/briefing/{name} is there')
with wave.open(os.path.join(DATA, 'two_ways_to_play.wav')) as w:
    seconds = w.getnframes() / w.getframerate()
    check(w.getsampwidth() == 2, f'the voice-over is 16 bit PCM ({w.getsampwidth() * 8} bit, {w.getframerate()} Hz, {w.getnchannels()} channel)')
check(abs(seconds - length) < 0.1, f'the recording ({seconds:.2f} s) is the length the page is timed for ({length} s)')

# the lines: ascending, inside the recording, each beat in order
cues = re.findall(r'\{([0-9.]+)f, (kBrief[A-Za-z]+), N_\("((?:[^"\\]|\\.)*)"\)\}', src)
check(len(cues) == 19, f'{len(cues)} lines')
times = [float(t) for t, _, _ in cues]
check(times == sorted(times) and times[0] == 0.0 and times[-1] < length, 'the lines start at 0, in order, inside the recording')
beats = ['kBriefTwo', 'kBriefClassic', 'kBriefReborn', 'kBriefRule', 'kBriefControl', 'kBriefEnd']
order = [beats.index(b) for _, b, _ in cues]
check(order == sorted(order) and set(order) == set(range(len(beats))), 'every scene has lines, in order')

# the timed items (fades, slider moves, rows): inside the recording
timed = [float(x) for x in re.findall(r'BriefIn\(t, ([0-9.]+)f \* k\)', src)]
timed += [float(x) for x in re.findall(r'\{N_\("[^"]+"\), ([0-9.]+)f, (?:true|false)\}', src)]
timed += [float(x) for x in re.findall(r'\{([0-9.]+)f, [0-9]+, [0-2]\}', src)]
timed += [float(x) for x in re.findall(r'note\([^;]*?, ([0-9.]+)f\)', src)]
timed += [float(x) for x in re.findall(r'(?:item|header)\(TR\("[^"]*"\), ([0-9.]+)f', src)]
check(len(timed) >= 25 and all(0 < t < length for t in timed), f'{len(timed)} timed items, all inside the recording')

# the translations of every line and label shown
keys = json.load(open(os.path.join(ROOT, 'bf', 'lang', 'keys.json'), encoding='utf-8'))
shown = [re.sub(r'\\xC2\\xB7', '·', l) for _, _, l in cues]
shown += [re.sub(r'\\xC2\\xB7', '·', s) for s in re.findall(r'TR\("((?:[^"\\]|\\.)*)"\)', src)]
shown = [s.replace('\\xC3\\x97', '×') for s in shown]
for code in ('fr', 'de', 'it', 'es', 'ja'):
    table = json.load(open(os.path.join(ROOT, 'bf', 'lang', code + '.json'), encoding='utf-8'))
    missing = [s for s in shown if s not in table]
    check(not missing, f'{code}: every line and label translated' + (f' (missing {missing[:3]})' if missing else ''))
check(all(s in keys for s in shown), 'every line and label is a key of keys.json (lang_tool extract)')

print('FAILED' if fails else 'ALL OK', f'({len(fails)} failed)')
sys.exit(1 if fails else 0)
