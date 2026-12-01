"""Community servers that have not updated yet, without the game (server/plasma.py server_needs_update,
Registry.needs_update): a backend of its own on 127.0.0.5 (ports 18941, 18946, 18950; a second one on 18951, 18956,
18960; nothing of a running backend is touched) with the build check on (--check-servers: a folder of test manifests
for 0.4.8.5 and 0.4.8.6) and an official key of its own. Registers an official server, a community server on 0.4.8.6,
one on 0.4.8.5, one that says no version, an unlisted one on 0.4.8.5 found by Direct connect, and a match hosted from
a game on 0.4.8.5. Checks the
list's rows ("version", "needs_update"), find, reserve's answers for a 0.4.8.6 game, a 0.4.8.5 game and a test build
newer than the release, and a second backend without the build check (a LAN or private one) that never blocks.

    python -I tools/test_server_update_gate.py
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'server'))
import gmhost  # noqa: E402

PY = sys.executable
HOST = '127.0.0.5'
FAILS = []


def check(what, ok, detail=''):
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', what, '' if ok else '   ' + str(detail)[:500]))
    if not ok:
        FAILS.append(what)


def ask(reg, obj):
    s = socket.create_connection((HOST, reg), timeout=5)
    s.sendall((json.dumps(obj) + '\n').encode())
    line = s.makefile().readline()
    s.close()
    return json.loads(line)


def game(version):
    return {'version': version, 'platform': 'windows', 'notice': 1}


def start_backend(tmp, tag, ports, extra):
    fesl, theater, reg = ports
    p = subprocess.Popen([PY, '-I', os.path.join(ROOT, 'server', 'plasma.py'), '--host', HOST, '--port', str(fesl),
                          '--theater-port', str(theater), '--registry-port', str(reg), '--login-delay', '0',
                          '--no-create', '--log', os.path.join(tmp, tag + '.log')] + extra,
                         cwd=ROOT, stdout=open(os.path.join(tmp, tag + '.out'), 'w'), stderr=subprocess.STDOUT)
    for _ in range(50):
        try:
            socket.create_connection((HOST, reg), timeout=1).close()
            break
        except OSError:
            time.sleep(0.2)
    return p


def main():
    tmp = tempfile.mkdtemp(prefix='bf-vgate-')
    attest = os.path.join(tmp, 'attest')
    os.makedirs(attest)
    digests = {}
    for v in ('0.4.8.5', '0.4.8.6'):
        files = {'bin/bf1943.exe': 'aa' + v, 'server/gmhost.py': 'bb' + v}
        with open(os.path.join(attest, 'BF1943-Reborn-Server-%s-windows.json' % v), 'w', encoding='utf-8') as f:
            json.dump({'version': v, 'platform': 'windows', 'files': files}, f)
        digests[v] = gmhost.build_digest(files)
    key_file = os.path.join(tmp, 'official.key')
    with open(key_file, 'wb') as f:
        f.write(os.urandom(32).hex().encode())
    key = gmhost.read_key(key_file)
    seed = os.urandom(32)

    main_ports, lan_ports = (18941, 18946, 18950), (18951, 18956, 18960)
    backends = [start_backend(tmp, 'main', main_ports, ['--check-servers', attest, '--official-key-file', key_file]),
                start_backend(tmp, 'lan', lan_ports, [])]
    links = []
    try:
        def register(reg, name, port, version=None, official=False, listed=True, description='', game_host=False):
            m = {'op': 'register', 'name': name, 'port': port, 'map': 'Wake Island', 'max_players': 32, 'tick': 60,
                 'description': description, 'listed': listed, 'address': ['127.0.0.2', port]}
            if game_host:  # the game's own host (gm_host.cpp): a top-level "version", no build report
                m['version'] = version
            elif version is not None:  # a server package (gmhost.py): its build report
                digest = digests.get(version, 'ff' * 32)
                m['build'] = {'version': version, 'platform': 'windows', 'digest': digest, 'files': 2}
                m['host'] = gmhost.host_proof(seed, name, digest)
            if official:
                m['official'] = gmhost.official_code(key, name)
            s = socket.create_connection((HOST, reg), timeout=5)
            s.sendall((json.dumps(m) + '\n').encode())
            reply = json.loads(s.makefile().readline())
            links.append(s)
            return reply

        reg = main_ports[2]
        gid = {
            'official': register(reg, 'Official one', 19000, '0.4.8.6', official=True)['gid'],
            'new': register(reg, 'Community new', 19001, '0.4.8.6')['gid'],
            'old': register(reg, 'Community old', 19002, '0.4.8.5')['gid'],
            'nover': register(reg, 'Community no version', 19003)['gid'],
            'unlisted_old': register(reg, 'Unlisted old', 19004, '0.4.8.5', listed=False)['gid'],
            'pm_old': register(reg, 'Someone\'s match', 19005, '0.4.8.5', description='[player host] hi',
                               game_host=True)['gid'],
        }
        time.sleep(0.5)

        rows = {r['name']: r for r in ask(reg, dict(game('0.4.8.6'), op='list'))['servers']}
        check('list: official, new and old community servers listed',
              {'Official one', 'Community new', 'Community old'} <= set(rows), sorted(rows))
        check('list: no-version server hidden by the build check (as before)', 'Community no version' not in rows)
        check('list: every row says its version', rows.get('Community old', {}).get('version') == '0.4.8.5' and
              rows.get('Community new', {}).get('version') == '0.4.8.6', rows.get('Community old'))
        check('list (0.4.8.6 game): the 0.4.8.5 community server needs an update',
              rows.get('Community old', {}).get('needs_update') is True, rows.get('Community old'))
        check('list (0.4.8.6 game): the 0.4.8.6 community server does not', 'needs_update' not in rows.get('Community new', {}))
        check('list (0.4.8.6 game): the official server does not', 'needs_update' not in rows.get('Official one', {}))

        rows5 = {r['name']: r for r in ask(reg, dict(game('0.4.8.5'), op='list'))['servers']}
        check('list (0.4.8.5 game): nothing needs an update (no gate in this test)',
              not any(r.get('needs_update') for r in rows5.values()), rows5)

        def reserve(g, v):
            return ask(reg, dict(game(v), op='reserve', gid=gid[g], id='0000ABCD'))

        r = reserve('old', '0.4.8.6')
        check('reserve old (0.4.8.6 game): server_outdated with the words',
              r.get('op') == 'server_outdated' and r.get('title') == 'SERVER NOT UPDATED YET' and
              'official Reborn servers' in r.get('message', '') and r.get('server_version') == '0.4.8.5', r)
        check('reserve old: no word "reserved" in the refusal', 'reserved' not in json.dumps(r))
        check('reserve new (0.4.8.6 game): reserved', reserve('new', '0.4.8.6').get('op') == 'reserved')
        check('reserve official (0.4.8.6 game): reserved', reserve('official', '0.4.8.6').get('op') == 'reserved')
        check('reserve old (0.4.8.5 game): reserved', reserve('old', '0.4.8.5').get('op') == 'reserved')
        check('reserve no-version server (0.4.8.6 game): server_outdated', reserve('nover', '0.4.8.6').get('op') == 'server_outdated')
        check('reserve unlisted 0.4.8.5 (0.4.8.6 game): server_outdated',
              reserve('unlisted_old', '0.4.8.6').get('op') == 'server_outdated')
        check('reserve a game-hosted match on 0.4.8.5 (0.4.8.6 game): reserved (never blocked)',
              reserve('pm_old', '0.4.8.6').get('op') == 'reserved')
        check('reserve old for a game that says no version: not server_outdated',
              ask(reg, {'op': 'reserve', 'gid': gid['old']}).get('op') != 'server_outdated')

        found = ask(reg, dict(game('0.4.8.6'), op='find', address='127.0.0.2', port=19004)).get('server') or {}
        check('find (Direct connect) the unlisted 0.4.8.5 server: needs_update', found.get('needs_update') is True, found)
        found = ask(reg, dict(game('0.4.8.6'), op='find', address='127.0.0.2', port=19001)).get('server') or {}
        check('find the 0.4.8.6 server: no needs_update', found.get('gid') == gid['new'] and 'needs_update' not in found,
              found)

        # A test build newer than the release while the gate names 0.4.8.6: the gate's version is the bar.
        backends[0].terminate()
        backends[0].wait(10)
        for s in links:
            s.close()
        links.clear()
        backends[0] = start_backend(tmp, 'main2', main_ports, ['--check-servers', attest, '--official-key-file', key_file,
                                                               '--required-version', '0.4.8.6'])
        gid['new'] = register(reg, 'Community new', 19001, '0.4.8.6')['gid']
        gid['old'] = register(reg, 'Community old', 19002, '0.4.8.5')['gid']
        time.sleep(0.5)
        rows = {r['name']: r for r in ask(reg, dict(game('0.4.8.7-test1'), op='list'))['servers']}
        check('gate 0.4.8.6, test build 0.4.8.7-test1: the 0.4.8.6 server is joinable',
              'needs_update' not in rows.get('Community new', {'needs_update': 1}), rows.get('Community new'))
        check('gate 0.4.8.6, test build 0.4.8.7-test1: the 0.4.8.5 server needs an update',
              rows.get('Community old', {}).get('needs_update') is True, rows.get('Community old'))
        check('gate 0.4.8.6, 0.4.8.5 game: the version gate answers first (outdated)',
              reserve('old', '0.4.8.5').get('op') == 'outdated')

        # A LAN or private backend (no build check): never blocks.
        lreg = lan_ports[2]
        lgid = register(lreg, 'LAN old', 19010, '0.4.8.5')['gid']
        time.sleep(0.3)
        lrows = ask(lreg, dict(game('0.4.8.6'), op='list'))['servers']
        check('no build check: the 0.4.8.5 server is listed, not marked',
              len(lrows) == 1 and lrows[0].get('version') == '0.4.8.5' and 'needs_update' not in lrows[0], lrows)
        check('no build check: reserve answers reserved',
              ask(lreg, dict(game('0.4.8.6'), op='reserve', gid=lgid)).get('op') == 'reserved')
    finally:
        for s in links:
            s.close()
        for p in backends:
            p.terminate()
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()
    print('%d failed' % len(FAILS) if FAILS else 'all passed')
    print('logs: %s' % tmp)
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
