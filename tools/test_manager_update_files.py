"""A server package update removes the program files the new package no longer has (no network, no game).

    python -I tools/test_manager_update_files.py

Checks (30 Nov 2026): after an update, a program file (bin, server, python) the new package does not have is gone, so
the build check's digest is the new package's and the main backend lists the server (27 Nov: servers updated from
0.4.8 to 0.4.8.2 kept SDK v0.10's runtime and were hidden). Kept: the new package's files, crash cores, Python's caches,
the host's own (server.json, package.json, game, logs).
"""
import io
import os
import sys
import tarfile
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = tempfile.mkdtemp(prefix='bf-update-files-test-')
os.environ['BF_SERVER_DATA'] = DATA
sys.path.insert(0, os.path.join(ROOT, 'server'))
import manager  # noqa: E402

FAILS = []


def check(what, ok, detail=''):
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', what, '' if ok else '   ' + str(detail)[:300]))
    if not ok:
        FAILS.append(what)


def write(root, rel, data=b'x'):
    path = os.path.join(root, *rel.split('/'))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)


NEW = ('bin/bf1943', 'bin/librexkernel.so', 'server/manager.py', 'server/gmhost.py', 'python/lib/os.py',
       'version.txt', 'package.json')


def package(path):
    with tarfile.open(path, 'w:gz') as t:
        for rel in NEW:
            data = b'{"night_ops":true}' if rel == 'package.json' else ('new ' + rel).encode()
            info = tarfile.TarInfo('BF1943-Reborn-Server-9.9.9-linux/' + rel)
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))


def main():
    archive = os.path.join(DATA, 'update.tar.gz')
    package(archive)
    root = tempfile.mkdtemp(prefix='bf-update-root-')
    for rel in NEW:
        write(root, rel, b'old')
    dropped = ('bin/librexruntime.so', 'bin/oldplugin.dll', 'server/retired_module.py', 'python/lib/gone.py')
    for rel in dropped:
        write(root, rel)
    kept = ('bin/core.4242', 'server/__pycache__/manager.cpython-312.pyc', 'server/old_cache.pyc', 'server.json',
            'game/default.xex', 'logs/server1/server.log', 'logs/server1/user/bots/Wake_Island.txt')
    for rel in kept:
        write(root, rel)
    manager.ROOT = root
    notes = []
    manager.install_package(archive, root, notes.append)
    present = lambda rel: os.path.exists(os.path.join(root, *rel.split('/')))
    check('the files the new package dropped are gone', not any(present(r) for r in dropped),
          [r for r in dropped if present(r)])
    check('the new package\'s files are there, new', all(present(r) for r in NEW) and
          open(os.path.join(root, 'server', 'manager.py'), 'rb').read() == b'new server/manager.py')
    check('crash cores, Python caches and the host\'s own are kept', all(present(r) for r in kept),
          [r for r in kept if not present(r)])
    check('the manager says what it removed', any('no longer has removed' in n for n in notes), notes)
    print('%d failed' % len(FAILS))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
