#!/usr/bin/env python3
"""Merges the translators' batches (bf/lang/out_<code>_<n>.json) into bf/lang/<code>.json (TRANSLATING.md), keeping
what <code>.json already had for keys no batch covers, and lists words translated differently in the two batches
(the same English word in capitals and not, e.g. "Back" / "BACK", should read alike).

    python tools/lang_merge.py [codes...]
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANG = os.path.join(ROOT, 'bf', 'lang')


def main():
    codes = sys.argv[1:] or ['fr', 'de', 'it', 'es', 'ja']
    keys = json.load(open(os.path.join(LANG, 'keys.json'), encoding='utf-8'))
    for code in codes:
        path = os.path.join(LANG, f'{code}.json')
        table = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
        batches = sorted(glob.glob(os.path.join(LANG, f'out_{code}_*.json')))
        for b in batches:
            table.update(json.load(open(b, encoding='utf-8')))
        table = {k: table[k] for k in sorted(table) if k in keys}
        json.dump(table, open(path, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
        print(f'{code}: {len(table)}/{len(keys)} from {len(batches)} batch(es)')
        # The same text in other case should translate alike (only short labels: one to three words).
        by_lower = {}
        for k, v in table.items():
            if len(k.split()) <= 3:
                by_lower.setdefault(k.lower(), []).append((k, v))
        for group in by_lower.values():
            if len(group) > 1 and len({v.lower() for _, v in group}) > 1:
                print('   differs:', '; '.join(f'{k!r} -> {v!r}' for k, v in group))


if __name__ == '__main__':
    main()
