"""The shared bot data's hand-off in the server host (server/gmhost.py BotShare), with no game and no backend.

    python -I tools/test_botshare.py

Checks (30 Nov 2026):
- An upload sends the file whole (its parts put together and unpacked are the file) and deletes it once taken.
- A signed set from the backend is checked and written whole, version.txt included; a file with a wrong checksum
  refuses the set and writes nothing.
- Neither holds the host's loop (which passes every player's game packets): the loop is never late by more than
  LATE_MS while a 5 MB file is packed or a set is unpacked (before: 250 ms on the development PC for a 5 MB grid).
"""
import asyncio
import base64
import hashlib
import json
import os
import random
import sys
import tempfile
import time
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'server'))
import botdata  # noqa: E402
import ed25519  # noqa: E402
import gmhost  # noqa: E402

LATE_MS = 60
FAILS = []


def check(what, ok, detail=''):
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', what, '' if ok else '   ' + str(detail)[:300]))
    if not ok:
        FAILS.append(what)


def grid_like(size, seed):
    """Bytes that take about as long to compress as a level's grid (short runs of 32 values: ~0.4 of their size, a
    5 MB one ~300 ms at level 6 on the development PC; Wake_Island.grid: 0.27, 250 ms)."""
    r = random.Random(seed)
    out = bytearray()
    while len(out) < size:
        out += bytes([r.randrange(32)]) * r.randrange(1, 6)
    return bytes(out[:size])


async def watch(lates, stop):
    while not stop.is_set():
        s = time.perf_counter()
        await asyncio.sleep(0.002)
        lates.append((time.perf_counter() - s - 0.002) * 1000)


async def upload_case():
    d = tempfile.mkdtemp(prefix='bf-botshare-up-')
    os.makedirs(os.path.join(d, 'outbox'))
    name = 'Wake_Island.%d.grid' % int(time.time() * 1000)
    data = grid_like(5 << 20, 1)
    with open(os.path.join(d, 'outbox', name), 'wb') as f:
        f.write(data)
    bs = gmhost.BotShare(d, [], lambda t: print('   host: ' + t))
    sent = []

    def send(m):
        sent.append(m)
        if m['part'] == m['parts'] - 1:
            asyncio.get_running_loop().call_later(0.05, bs.ack, {'id': m['id'], 'ok': True})

    class Writer:
        async def drain(self):
            pass
    lates, stop = [], asyncio.Event()
    w = asyncio.get_running_loop().create_task(watch(lates, stop))
    await asyncio.sleep(0.05)  # the watch running first
    ok = await bs.upload(name, send, Writer())
    stop.set()
    await w
    whole = zlib.decompress(base64.b64decode(''.join(m['data'] for m in sorted(sent, key=lambda m: m['part']))))
    check('upload: answered', ok is True)
    check('upload: the parts make the file', whole == data, (len(whole), len(data)))
    check('upload: the file is deleted once taken', not os.path.exists(os.path.join(d, 'outbox', name)))
    check('upload: the loop never late by %d ms' % LATE_MS, max(lates) < LATE_MS, '%.0f ms' % max(lates))
    print('   (loop late at most %.1f ms over %d looks)' % (max(lates), len(lates)))


async def receive_case(bad=False):
    key = b'a test official key, never the real one, 40 chars'
    pub = ed25519.public_key(botdata.seed_from_key(key))
    files = {'Wake_Island.grid': grid_like(5 << 20, 2), 'Wake_Island.txt': grid_like(800 << 10, 3),
             'version.txt': b'version 7\n'}
    man = json.dumps({'version': 7, 'files': {n: {'size': len(b), 'sha256': hashlib.sha256(b).hexdigest()}
                                               for n, b in files.items()}})
    sig = botdata.sign_manifest(key, man)
    d = tempfile.mkdtemp(prefix='bf-botshare-in-')
    bs = gmhost.BotShare(d, [pub], lambda t: print('   host: ' + t))
    # The backend's lines made first (packing them here is the test's work, not the host's).
    packed = {n: base64.b64encode(zlib.compress(b[:-1] + b'x' if bad and n == 'Wake_Island.txt' else b, 6)).decode()
              for n, b in files.items()}
    lates, stop = [], asyncio.Event()
    w = asyncio.get_running_loop().create_task(watch(lates, stop))
    await asyncio.sleep(0.05)  # the watch running first
    bs.receive({'op': 'bot_data', 'version': 7, 'manifest': man, 'sig': sig})
    for n, b64 in packed.items():
        parts = max(1, -(-len(b64) // bs.CHUNK))
        for i in range(parts):
            bs.receive({'op': 'bot_data_part', 'version': 7, 'name': n, 'part': i, 'parts': parts,
                        'data': b64[i * bs.CHUNK:(i + 1) * bs.CHUNK]})
            await asyncio.sleep(0)  # the backend's lines come one by one
    version = os.path.join(d, 'network', 'version.txt')
    for _ in range(200):
        if os.path.exists(version) or (bad and bs.incoming is None):
            break
        await asyncio.sleep(0.05)
    await asyncio.sleep(0.2)
    stop.set()
    await w
    if bad:
        check('receive: a wrong checksum refuses the set', bs.incoming is None and not os.path.exists(version))
        return
    same = all(open(os.path.join(d, 'network', n), 'rb').read() == b for n, b in files.items())
    check('receive: the set is written whole', os.path.exists(version) and same)
    check('receive: the loop never late by %d ms' % LATE_MS, max(lates) < LATE_MS, '%.0f ms' % max(lates))
    print('   (loop late at most %.1f ms over %d looks)' % (max(lates), len(lates)))


def main():
    asyncio.run(upload_case())
    asyncio.run(receive_case())
    asyncio.run(receive_case(bad=True))
    print('%d failed' % len(FAILS))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
