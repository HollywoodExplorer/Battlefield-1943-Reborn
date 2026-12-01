"""Trusted Community Servers run the presets only (TekRantGaming, 1 Dec 2026: "trusted community servers need to run the
presets only or they lose the flag and go back to a normal community server. If an already approved server then switches
back to a preset they automatically get listed again ... what I mean by presets is the classic and the reborn operations
one"). His picks the same day: Reborn Operations' cloud height, wind and cloud change rate stay as shipped (the manager
greys them); its night/dawn times, rotation and Coral Sea are its own options; an admin's F9 for the rest of a round is
part of it; a host from before 0.4.8.6 (it says nothing of its world) is a normal community server until it updates.
Without the game.

Checks:
- server/plasma.py world_preset: Classic, Reborn Operations (any times), customised (each switch), a changed Reborn
  world (each of the three), an older host, an old Night Ops host.
- server/manager.py: a Reborn Operations server gets the preset's three whatever was saved, and its host the same
  values; a customised Classic server keeps its own; server_status passes the host's "trust" to the page and the
  approval is remembered (trusted_host.json) for the Edit page while the servers are stopped.
- End to end on 127.0.0.5 (FESL 18641, Theater 18646, registry 18650; nothing else of another backend is touched): a
  backend with a promoted list, real hosts (gmhost.py) with host keys:
  trusted + Classic = trusted; trusted + Reborn Operations (both times, night only) = trusted; trusted + customised
  (--custom-world, --day-night, --weather-system) = a normal community server; trusted + Reborn with a changed wind or
  cloud height = normal; a host not in the list = community; one trusted server started Classic, then customised,
  then Classic again: trusted, normal, trusted again with no change to the list; the backend's log lines; each host's
  status file (what its manager shows); an older host's registration = normal; a Custom Match style status turning
  customised = normal at once, its host told; the rows as an older game (0.4.8.5) and Direct connect get them.

    python -I tools/test_trusted_presets.py [--keep]
"""
import atexit
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = tempfile.mkdtemp(prefix='bf-trusted-presets-data-')
os.environ['BF_SERVER_DATA'] = DATA
sys.path.insert(0, os.path.join(ROOT, 'server'))
import gmhost  # noqa: E402
import manager  # noqa: E402
import plasma  # noqa: E402

PY = sys.executable
HOST = '127.0.0.5'
FESL, THEATER, REG = 18641, 18646, 18650
FAILS = []


def check(what, ok, detail=''):
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', what, '' if ok else '   ' + str(detail)[:600]), flush=True)
    if not ok:
        FAILS.append(what)


def read(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            return f.read()
    except OSError:
        return ''


def wait_for(test, seconds):
    end = time.time() + seconds
    while time.time() < end:
        try:
            if test():
                return True
        except (OSError, ValueError, KeyError, TypeError):
            pass
        time.sleep(0.3)
    return False


# ---------------------------------------------------------------------------------------------------- world_preset
wp = plasma.world_preset
REBORN = {'custom_world': False, 'event': 'reborn_ops', 'times': ['night', 'dawn'],
          'world': {'cloud_rate': 0.33, 'wind': 0.3, 'cloud_height': 450.0}}
check('world_preset: a plain server is Classic', wp({'custom_world': False}) == ('classic', ''))
check('world_preset: Classic with day and night or the weather system off but values given is Classic',
      wp({'custom_world': False, 'day_night': False, 'weather_system': False})[0] == 'classic')
for what, m in (('Customise the world', {'custom_world': True}), ('day and night', {'custom_world': False, 'day_night': True}),
                ('the weather system', {'custom_world': False, 'weather_system': True})):
    p, why = wp(m)
    check('world_preset: %s is no preset ("customised")' % what, p == '' and 'customised' in why, (p, why))
check('world_preset: Reborn Operations as shipped', wp(REBORN) == ('reborn_ops', ''))
for times in (['night'], ['dawn']):
    check('world_preset: Reborn Operations with %s only is still the preset' % times[0],
          wp(dict(REBORN, times=times))[0] == 'reborn_ops')
for key, value in (('wind', 0.8), ('cloud_rate', 0.9), ('cloud_height', 300.0)):
    p, why = wp(dict(REBORN, world=dict(REBORN['world'], **{key: value})))
    check('world_preset: Reborn Operations with its %s changed is no preset' % key.replace('_', ' '),
          p == '' and key.replace('_', ' ') in why, (p, why))
check('world_preset: Reborn Operations within a rounding of the preset is the preset',
      wp(dict(REBORN, world={'cloud_rate': 0.3301, 'wind': 0.2999, 'cloud_height': 450.2}))[0] == 'reborn_ops')
check('world_preset: Reborn Operations whose world is not said is no preset',
      wp({k: v for k, v in REBORN.items() if k != 'world'})[0] == '')
check('world_preset: a nonsense world value is no preset', wp(dict(REBORN, world={'cloud_rate': 'x', 'wind': None}))[0] == '')
p, why = wp({'name': 'old', 'night': False})
check('world_preset: an older host (no custom_world) is no preset', p == '' and 'older' in why, (p, why))
check('world_preset: an old Night Ops host is no preset', wp({'custom_world': False, 'night': True})[0] == '')

# ---------------------------------------------------------------------------------------------------- manager


def server(**fields):
    return manager.clean_config({'servers': [dict({'name': 'Test', 'maps': ['wake', 'iwo']}, **fields)]})['servers'][0]


def commands(entry):
    m = manager.Manager.__new__(manager.Manager)
    m.cfg = manager.clean_config({'servers': [entry]})
    m.flags = {'official': False, 'night_ops': True, 'main_backend': False}
    return manager.Manager.commands(m, 1)[1]


s = server(event='reborn_ops', wind=80, cloud_rate=90, cloud_height=300)
check("manager: a Reborn Operations server gets the preset's cloud rate, wind and cloud height whatever was saved",
      (s['cloud_rate'], s['wind'], s['cloud_height']) == (33, 30, 450), s)
h = commands(s)
check('manager: ... and its host the same values (--cloud-rate 0.33, --wind 0.3, --cloud-height 450)',
      h[h.index('--cloud-rate') + 1] == '0.33' and h[h.index('--wind') + 1] == '0.3' and
      h[h.index('--cloud-height') + 1] == '450', ' '.join(h))
s = server(night=True, wind=70)  # a Night Ops server.json of 0.4.8: Reborn Operations at night
check('manager: a Night Ops server.json from before gets the preset too', s['event'] == 'reborn_ops' and s['wind'] == 30, s)
s = server(custom_world=True, wind=70, cloud_height=300)
check('manager: a customised Classic server keeps its own wind and cloud height', s['wind'] == 70 and s['cloud_height'] == 300, s)


class Proc:
    def poll(self):
        return None


def status_of(status):
    m = manager.Manager.__new__(manager.Manager)
    m.cfg = manager.clean_config({'servers': [{'name': 'Test', 'maps': ['wake']}]})
    m.run = {1: {'wanted': True, 'game': Proc(), 'host': Proc()}}
    os.makedirs(m.server_dir(1), exist_ok=True)
    with open(os.path.join(m.server_dir(1), 'status.json'), 'w', encoding='utf-8') as f:
        json.dump(status, f)
    return m, m.server_status(1)


m, out = status_of({'state': 'registered', 'gid': '201'})
check('manager: a host the backend said nothing of: not trusted, nothing remembered',
      out['trusted'] is False and out['trust_approved'] is False and not m.trust_known() and
      not os.path.exists(manager.TRUST_FILE), out)
m, out = status_of({'state': 'registered', 'trust_approved': True, 'trusted': False,
                    'trust_why': 'its world is customised'})
check("manager: the host's trust passed to the page (paused, why)", out['trust_approved'] and not out['trusted'] and
      out['trust_why'] == 'its world is customised', out)
m2 = manager.Manager.__new__(manager.Manager)
check('manager: the approval remembered for the Edit page (trusted_host.json, a new manager reads it)',
      m2.trust_known() is True and json.loads(read(manager.TRUST_FILE)).get('approved') is True, read(manager.TRUST_FILE))
m, out = status_of({'state': 'registered', 'trust_approved': True, 'trusted': True, 'trust_why': ''})
check('manager: trusted', out['trusted'] and out['trust_approved'], out)
m, out = status_of({'state': 'registered', 'trust_approved': False, 'trusted': False})
check('manager: a host no longer approved (demoted) is forgotten',
      not out['trust_approved'] and json.loads(read(manager.TRUST_FILE)).get('approved') is False, read(manager.TRUST_FILE))

# ---------------------------------------------------------------------------------------------------- end to end
keep = '--keep' in sys.argv
base = tempfile.mkdtemp(prefix='bf-trusted-presets-e2e-')
pkg = os.path.join(base, 'pkg')  # a tiny stand-in package: the build report is made from it (no build check here)
os.makedirs(os.path.join(pkg, 'server'))
with open(os.path.join(pkg, 'version.txt'), 'w') as f:
    f.write('0.4.8.6-test\n')
procs = []
atexit.register(lambda: [p.kill() for p in procs if p.poll() is None])


def start(args, out, env=None):
    p = subprocess.Popen([PY, '-I'] + args, cwd=ROOT, stdout=open(out, 'w'), stderr=subprocess.STDOUT,
                         env=env or dict(os.environ), creationflags=0x08000000 if os.name == 'nt' else 0)
    procs.append(p)
    return p


def ask(obj):
    with socket.create_connection((HOST, REG), timeout=10) as s:
        s.sendall((json.dumps(obj) + '\n').encode())
        return json.loads(s.makefile().readline())


def listed(version='0.4.8.6'):
    return {r['name']: r for r in ask({'op': 'list', 'version': version, 'platform': 'windows'})['servers']}


SEED = os.urandom(32)  # the trusted host's key: every server of one host shares it
OTHER = os.urandom(32)
seed_file, other_file = os.path.join(base, 'host.key'), os.path.join(base, 'other.key')
for path, seed in ((seed_file, SEED), (other_file, OTHER)):
    with open(path, 'w') as f:
        f.write(seed.hex())
import ed25519  # noqa: E402  (server/ed25519.py)
TRUSTED_KEY = ed25519.public_key(SEED).hex()
promoted_file = os.path.join(base, 'promoted_servers.json')
with open(promoted_file, 'w') as f:
    json.dump({'servers': [{'key': TRUSTED_KEY, 'note': 'test host', 'since': '2026-12-01 00:00:00 UTC'}]}, f)
backend_log = os.path.join(base, 'plasma.log')
start(['server/plasma.py', '--host', HOST, '--theater-host', HOST, '--port', str(FESL), '--theater-port', str(THEATER),
       '--registry-port', str(REG), '--promoted-file', promoted_file, '--log', backend_log], os.path.join(base, 'p.out'))
check('e2e: the test backend answers', wait_for(lambda: ask({'op': 'list'}) is not None, 20), read(os.path.join(base, 'p.out')))
HOSTS = {}


def host(name, port, extra, key=seed_file):
    env = dict(os.environ, BF_SERVER_ROOT=pkg)
    HOSTS[name] = (port, os.path.join(base, 'status_%d.json' % port))
    return start(['server/gmhost.py', '--backend', '%s:%d' % (HOST, REG), '--listen', '%s:%d' % (HOST, port),
                  '--game-server', '%s:9' % HOST, '--name', name, '--host-key-file', key,
                  '--status-file', HOSTS[name][1], '--log', os.path.join(base, 'host_%d.log' % port)] + extra,
                 os.path.join(base, 'h%d.out' % port), env)


def trust_line(f):
    """The next "trust" line a host's registry link gets (a "reachable" one may come first)."""
    for _ in range(5):
        m = json.loads(f.readline())
        if m.get('op') == 'trust':
            return m
    return {}


def status(name):
    return json.loads(read(HOSTS[name][1]) or '{}')


START = [('Trusted Classic', 18660, []),
         ('Trusted Reborn', 18661, ['--event', 'reborn_ops', '--times', 'night,dawn']),
         ('Trusted Reborn night only', 18662, ['--event', 'reborn_ops', '--times', 'night']),
         ('Trusted Customised', 18663, ['--custom-world']),
         ('Trusted Day and night', 18664, ['--day-night', '--time', '21']),
         ('Trusted Weather', 18665, ['--weather-system', '--weather', '0.8']),
         ('Trusted Reborn wind', 18666, ['--event', 'reborn_ops', '--wind', '0.8']),
         ('Trusted Reborn clouds', 18667, ['--event', 'reborn_ops', '--cloud-height', '300']),
         ('Untrusted Classic', 18668, [], other_file),
         ('Trusted Switch', 18669, [])]
for row in START:
    host(*row)
link = None
try:
    ok = wait_for(lambda: {n for n, *_ in START} <= set(listed()) and
                  all('trust_approved' in status(n) for n, *_ in START), 30)
    check('e2e: every host registered, listed and told its trust', ok,
          {n: (n in listed(), status(n).get('trust_approved')) for n, *_ in START})
    time.sleep(1)
    rows = listed()
    trusted = lambda r: r.get('promoted') is True and r.get('official') is True
    community = lambda r: r.get('promoted') is False and r.get('official') is False
    for name in ('Trusted Classic', 'Trusted Reborn', 'Trusted Reborn night only', 'Trusted Switch'):
        check('e2e: trusted + preset = trusted: "%s" on the Reborn tab, marked trusted' % name, trusted(rows[name]), rows[name])
        st = status(name)
        check('e2e: ... and its host is told so (its manager shows Trusted)', st.get('trust_approved') is True and
              st.get('trusted') is True and st.get('trust_why') == '', st)
    for name, why in (('Trusted Customised', 'customised'), ('Trusted Day and night', 'customised'),
                      ('Trusted Weather', 'customised'), ('Trusted Reborn wind', 'wind'),
                      ('Trusted Reborn clouds', 'cloud height')):
        check('e2e: trusted + not a preset = a normal community server: "%s"' % name, community(rows[name]), rows[name])
        st = status(name)
        check('e2e: ... its host told: approved, paused, why (%s)' % why, st.get('trust_approved') is True and
              st.get('trusted') is False and why in st.get('trust_why', ''), st)
    check('e2e: a customised trusted server is still listed as Reborn Operations (custom world)',
          rows['Trusted Customised'].get('event') == 'reborn_ops' and rows['Trusted Customised'].get('custom_world'),
          rows['Trusted Customised'])
    check('e2e: a host not in the list: community, told not approved', community(rows['Untrusted Classic']) and
          status('Untrusted Classic').get('trust_approved') is False, (rows['Untrusted Classic'], status('Untrusted Classic')))
    log = read(backend_log)
    check("e2e: the backend's log says each paused one (5) with why, and the approval stays",
          log.count("is a trusted host's") == 5 and 'its world is customised: listed as a normal community server' in log
          and "its Reborn Operations world is changed (wind)" in log and '(its approval stays)' in log, log[-1500:])
    host_log = read(os.path.join(base, 'host_18663.log'))
    check("e2e: the customised host's own log says it", 'listed as a normal community server until it runs' in host_log,
          host_log[-600:])
    # The rows as an older game gets them (0.4.8.5: it reads official and promoted only) and Direct connect.
    old = listed('0.4.8.5')
    check('e2e: an older game (0.4.8.5) sees the paused one as community, the trusted one as trusted',
          community(old['Trusted Customised']) and trusted(old['Trusted Classic']),
          (old['Trusted Customised'], old['Trusted Classic']))
    found = ask({'op': 'find', 'address': HOST, 'port': 18663, 'version': '0.4.8.6'}).get('server') or {}
    check('e2e: Direct connect (find) says not promoted for the paused one', found.get('promoted') is False and
          found.get('official') is False, found)

    # One trusted server: Classic (trusted above), then customised, then Classic again, the list untouched.
    next(p for p in procs if 'Trusted Switch' in p.args).terminate()
    check('e2e: Trusted Switch stopped: off the list', wait_for(lambda: 'Trusted Switch' not in listed(), 20))
    host('Trusted Switch', 18669, ['--custom-world', '--day-night', '--time', '21'])
    check('e2e: Trusted Switch customised: listed as a normal community server',
          wait_for(lambda: community(listed()['Trusted Switch']) and status('Trusted Switch').get('trusted') is False
                   and status('Trusted Switch').get('trust_approved') is True, 20), (listed().get('Trusted Switch'),
                                                                                    status('Trusted Switch')))
    procs[-1].terminate()
    check('e2e: Trusted Switch stopped again', wait_for(lambda: 'Trusted Switch' not in listed(), 20))
    host('Trusted Switch', 18669, [])
    check('e2e: Trusted Switch back on Classic: trusted again with nothing done',
          wait_for(lambda: trusted(listed()['Trusted Switch']) and status('Trusted Switch').get('trusted') is True, 20),
          (listed().get('Trusted Switch'), status('Trusted Switch')))
    log = read(backend_log)
    check("e2e: the backend's log says it was trusted again, back on the Classic preset",
          '"Trusted Switch" trusted again: back on the Classic preset' in log, log[-1500:])
    check('e2e: the promoted list was never changed', json.loads(read(promoted_file))['servers'][0]['key'] == TRUSTED_KEY)

    # An older host (no custom_world in its registration), with a valid host key: normal until it updates.
    build = {'version': '0.4.8.5', 'platform': 'windows', 'digest': 'ab' * 32, 'files': 1}
    with socket.create_connection((HOST, REG), timeout=10) as s:
        s.sendall((json.dumps({'op': 'register', 'name': 'Trusted Old', 'port': 18670, 'map': 'Wake Island',
                               'max_players': 32, 'maps': ['wake'], 'listed': True, 'address': [HOST, 18670],
                               'build': build, 'host': gmhost.host_proof(SEED, 'Trusted Old', build['digest'])})
                   + '\n').encode())
        f = s.makefile()
        f.readline()
        told = trust_line(f)
        check('e2e: an older trusted host (says nothing of its world): a normal community server',
              community(listed()['Trusted Old']), listed()['Trusted Old'])
        check('e2e: ... told why (an older server package)', told.get('op') == 'trust' and told.get('approved') is True and
              told.get('trusted') is False and 'older server package' in told.get('why', ''), told)
    # A Custom Match style host whose status turns customised after it registered trusted.
    link = socket.create_connection((HOST, REG), timeout=10)
    lf = link.makefile()
    build = {'version': '0.4.8.6-test', 'platform': 'windows', 'digest': 'cd' * 32, 'files': 1}
    link.sendall((json.dumps({'op': 'register', 'name': 'Trusted Match', 'port': 18671, 'map': 'Wake Island',
                              'max_players': 24, 'maps': ['wake'], 'listed': True, 'address': [HOST, 18671],
                              'custom_world': False, 'day_night': False, 'weather_system': False, 'build': build,
                              'host': gmhost.host_proof(SEED, 'Trusted Match', build['digest'])}) + '\n').encode())
    lf.readline()
    told = trust_line(lf)
    check('e2e: a trusted Classic registration: trusted, told so', trusted(listed()['Trusted Match']) and
          told.get('trusted') is True, (listed()['Trusted Match'], told))
    link.sendall((json.dumps({'op': 'status', 'players': 1, 'map': 'Wake Island', 'custom_world': True}) + '\n').encode())
    told = trust_line(lf)
    check('e2e: its status turns customised: a normal community server at once, its host told',
          community(listed()['Trusted Match']) and told.get('op') == 'trust' and told.get('trusted') is False and
          told.get('approved') is True, (listed()['Trusted Match'], told))
finally:
    if link:
        link.close()
    for p in procs:
        if p.poll() is None:
            p.terminate()
    for p in procs:
        try:
            p.wait(5)
        except subprocess.TimeoutExpired:
            p.kill()

print()
print('FAILED: %s' % ', '.join(FAILS) if FAILS else 'ALL PASSED')
print('(logs: %s)' % base)
if not keep and not FAILS:
    shutil.rmtree(DATA, ignore_errors=True)
sys.exit(1 if FAILS else 0)
