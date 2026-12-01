#!/usr/bin/env python3
"""Our menus' translations (bf/src/lang.h): every key translated in all five languages with the same {} fields, no
stale keys, bf/src/lang_strings.inc made from the JSON as it is now, and the language page's own words present.

    python -X utf8 tools/test_lang.py
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, 'tools', 'lang_tool.py')
INC = os.path.join(ROOT, 'bf', 'src', 'lang_strings.inc')


def run(*args):
    return subprocess.run([sys.executable, '-X', 'utf8', TOOL, *args], capture_output=True, text=True, encoding='utf-8')


def main():
    fails = []
    check = run('check')
    if check.returncode != 0:
        fails.append('lang_tool.py check failed:\n' + check.stdout)
    before = open(INC, encoding='utf-8').read()
    gen = run('gen')
    after = open(INC, encoding='utf-8').read()
    if gen.returncode != 0 or before != after:
        fails.append('bf/src/lang_strings.inc was not made from the current bf/lang/*.json (run lang_tool.py gen)')
        open(INC, 'w', encoding='utf-8', newline='\n').write(before)
    keys = json.load(open(os.path.join(ROOT, 'bf', 'lang', 'keys.json'), encoding='utf-8')) if os.path.exists(
        os.path.join(ROOT, 'bf', 'lang', 'keys.json')) else {}
    for k in ('CHOOSE YOUR LANGUAGE', 'CONTINUE', 'QUIT', 'YOUR SYSTEM', 'FIRST START', 'NEXT: GAME FILES',
              'BRING YOUR OWN COPY', 'QUICK PLAY', 'SERVER BROWSER', 'SETTINGS'):
        for code in ('fr', 'de', 'it', 'es', 'ja'):
            t = json.load(open(os.path.join(ROOT, 'bf', 'lang', f'{code}.json'), encoding='utf-8'))
            if not t.get(k) or (t[k] == k and code == 'ja'):
                fails.append(f'{code}: no translation of {k!r}')
    # The language line names its own language in each translation.
    line = 'The game and these menus will be in English from now on. You can change it any time in Settings.'
    own = {'fr': 'fran', 'de': 'Deutsch', 'it': 'italian', 'es': 'espa', 'ja': '日本語'}
    for code, word in own.items():
        t = json.load(open(os.path.join(ROOT, 'bf', 'lang', f'{code}.json'), encoding='utf-8'))
        if word.lower() not in t.get(line, '').lower():
            fails.append(f'{code}: the language page line does not name its language: {t.get(line)!r}')
    for f in fails:
        print('FAIL', f)
    print('OK' if not fails else f'{len(fails)} failure(s)')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
