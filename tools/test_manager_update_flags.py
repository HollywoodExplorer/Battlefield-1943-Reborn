"""A server package update keeps the host's own package.json flags (official, main_backend), with no network.

    python -I tools/test_manager_update_flags.py

Checks (30 Nov 2026): an update over the package itself merges the new package's night_ops into the host's flags (as
before); an update into the data folder's "program" (a package folder the manager cannot write: a Linux service user,
an AppImage) starts from the running package's flags, so an official server stays official after the hand-over.
"""
import io
import json
import os
import sys
import tarfile
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = tempfile.mkdtemp(prefix='bf-update-flags-test-')
os.environ['BF_SERVER_DATA'] = DATA
sys.path.insert(0, os.path.join(ROOT, 'server'))
import manager  # noqa: E402

FAILS = []


def check(what, ok, detail=''):
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', what, '' if ok else '   ' + str(detail)[:300]))
    if not ok:
        FAILS.append(what)


def package(path):
    """A minimal server package: its one folder, server/manager.py and a package.json with the game's flag."""
    with tarfile.open(path, 'w:gz') as t:
        for name, data in (('BF1943-Reborn-Server-9.9.9-linux/server/manager.py', b'# new\n'),
                           ('BF1943-Reborn-Server-9.9.9-linux/package.json', b'{"night_ops":true}'),
                           ('BF1943-Reborn-Server-9.9.9-linux/version.txt', b'9.9.9\n')):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))


def flags(folder):
    with open(os.path.join(folder, 'package.json')) as f:
        return json.load(f)


def main():
    archive = os.path.join(DATA, 'update.tar.gz')
    package(archive)
    own = {'official': True, 'main_backend': False}

    # Over the package itself.
    root = tempfile.mkdtemp(prefix='bf-update-root-')
    with open(os.path.join(root, 'package.json'), 'w') as f:
        json.dump(own, f)
    manager.ROOT = root
    manager.install_package(archive, root)
    check('over the package: the host\'s flags kept, night_ops added', flags(root) == dict(own, night_ops=True),
          flags(root))

    # Into the data folder's program.
    root = tempfile.mkdtemp(prefix='bf-update-root-')
    with open(os.path.join(root, 'package.json'), 'w') as f:
        json.dump(own, f)
    manager.ROOT = root
    target = os.path.join(DATA, 'program')
    manager.install_package(archive, target)
    check('into <data>/program: the host\'s flags kept, night_ops added', flags(target) == dict(own, night_ops=True),
          flags(target))
    check('into <data>/program: the new files are there',
          open(os.path.join(target, 'version.txt')).read().strip() == '9.9.9')
    print('%d failed' % len(FAILS))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
