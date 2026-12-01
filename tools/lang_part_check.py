#!/usr/bin/env python3
"""Checks one translator's output against its input (bf/lang/TRANSLATING.md):
    python tools/lang_part_check.py <todo.json> <out.json>
Every key of todo present in out, non-empty, with the same {} fields; no extra keys."""
import json
import re
import sys

FIELD = re.compile(r'\{(\d*)(:[^{}]*)?\}')


def fields(s):
    s = s.replace('{{', '').replace('}}', '')
    return sorted((m.group(2) or '') for m in FIELD.finditer(s)), len(FIELD.findall(s))


def main():
    todo = json.load(open(sys.argv[1], encoding='utf-8'))
    out = json.load(open(sys.argv[2], encoding='utf-8'))
    bad = 0
    for k in todo:
        v = out.get(k)
        if not isinstance(v, str) or not v.strip():
            print('MISSING or empty:', repr(k)); bad += 1; continue
        if fields(v) != fields(k):
            print('FIELDS differ:', repr(k), '->', repr(v)); bad += 1
    for k in out:
        if k not in todo:
            print('EXTRA key (not in the input, check it was copied exactly):', repr(k)); bad += 1
    print('OK' if not bad else f'{bad} problem(s)')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
