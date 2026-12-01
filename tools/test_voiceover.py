"""Checks for the first start's narrator (bf/src/game_menu_voiceover.inc): every language has every line the screens ask
for, each MP3 with its transcript, each a real MP3 under the repository's 1 MB limit, and the Windows package copies
them (Linux's AppImage copies the whole data folder).

    python -X utf8 tools/test_voiceover.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'bf', 'src', 'game_menu_voiceover.inc')
DATA = os.path.join(ROOT, 'bf', 'data', 'voice')
LANGS = ('en', 'fr', 'de', 'it', 'es', 'ja')  # lang.h Code()
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what)
    if not ok:
        fails.append(what)


src = open(SRC, encoding='utf-8').read()
lines = sorted(set(re.findall(r'"((?:onboarding|display|graphics|control|button|in_game|end_of)[a-z_]*)"', src)))
check(len(lines) == 8, f'the screens ask for {len(lines)} lines: {", ".join(lines)}')
check('"language_selection.mp3"' in src, 'the language page asks for language_selection.mp3')
for code in LANGS:
    for name in lines + ['language_selection']:
        mp3 = os.path.join(DATA, code, name + '.mp3')
        txt = os.path.join(DATA, code, name + '.txt')
        ok = os.path.isfile(mp3) and os.path.isfile(txt)
        size = os.path.getsize(mp3) if os.path.isfile(mp3) else 0
        head = open(mp3, 'rb').read(3) if ok else b''
        real = head == b'ID3' or (len(head) > 1 and head[0] == 0xFF and head[1] & 0xE0 == 0xE0)
        check(ok and real and 0 < size < (1 << 20), f'{code}/{name}.mp3 and .txt ({size // 1024} KB)')
extra = [f for code in LANGS for f in os.listdir(os.path.join(DATA, code))
         if os.path.splitext(f)[0] not in lines + ['language_selection']]
check(not extra, f'nothing else in data/voice ({", ".join(extra) or "none"})')

pkg = open(os.path.join(ROOT, 'tools', 'make_packages.ps1'), encoding='utf-8').read()
check('data\\voice' in pkg and '".mp3", ".txt"' in pkg, 'make_packages.ps1 copies data\\voice (MP3s and transcripts)')
check('data\\briefing' in pkg and 'two_ways_to_play.wav' in pkg, 'make_packages.ps1 copies data\\briefing (its WAV allowed)')

print('\n%d failed' % len(fails) if fails else '\nall passed')
sys.exit(1 if fails else 0)
