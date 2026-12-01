"""The server manager closing and starting again (a throwaway manager, no game, no backend, no router).

    python -I tools/test_manager_quit.py

Checks (30 Nov 2026):
- Quit (the page, Ctrl+C, Stop servers.bat, systemd's stop on a restart or a reboot) stops every server but keeps
  the running ones wanted: wanted.json lists them, so the next start brings them back. A server the owner stopped
  stays stopped. The page's Stop (all) still forgets them, as before.
- Leftovers from an earlier manager (pids.txt): a process started before its pids.txt was written is stopped; one
  started after it (its number given out again after a restart of the machine) and the manager's own are left alone.
"""
import json
import os
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = tempfile.mkdtemp(prefix='bf-quit-test-')
os.environ['BF_SERVER_DATA'] = DATA
sys.path.insert(0, os.path.join(ROOT, 'server'))
import manager  # noqa: E402

FAILS = []


def check(what, ok, detail=''):
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', what, '' if ok else '   ' + str(detail)[:300]))
    if not ok:
        FAILS.append(what)


def sleeper():
    """A Python process that waits (its program name holds "python", like a server's host)."""
    return subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])


def wanted_file():
    with open(os.path.join(manager.LOGS, 'wanted.json')) as f:
        return json.load(f)


def main():
    m = manager.Manager()
    m.cfg['upnp'], m.cfg['lan_only'] = False, True
    m.cfg['servers'] = [dict(m.cfg['servers'][0], port=18430 + i) for i in range(3)]
    os.makedirs(manager.LOGS, exist_ok=True)

    # Quit: servers 1 and 3 running, 2 stopped by the owner earlier.
    procs = {}
    for n in (1, 2, 3):
        procs[n] = (sleeper(), sleeper())
        m.run[n] = {'game': procs[n][0], 'host': procs[n][1], 'wanted': n != 2, 'restarts': [], 'wait_until': 0}
    m.stop_server(2)
    m.stop_for_quit()
    check('quit: wanted.json keeps the running servers', wanted_file() == [1, 3], wanted_file())
    check('quit: every server process ended', all(p.poll() is not None for pair in procs.values() for p in pair))
    check('quit: a second quit keeps the list', (m.stop_for_quit(), wanted_file())[1] == [1, 3], wanted_file())

    # The watch (every 2 s, a crashed server started again) starts nothing while the manager closes: the quit's servers
    # stay wanted, so without the closing flag it took them for crashed ones (seen in the Linux package's test).
    import threading
    calls = []
    m.start_server = lambda n, why='started': calls.append((n, why))
    watcher = threading.Thread(target=m.watch, daemon=True)
    watcher.start()
    import time as _t
    _t.sleep(5)
    check('quit: the watch starts nothing again while closing', not calls, calls)
    m.closing = False
    _t.sleep(4.5)
    check('... and does once not closing (the check itself works)', any(c[0] in (1, 3) for c in calls), calls)
    m.quit.set()
    watcher.join(5)
    m.quit.clear()
    del m.start_server

    # The page's Stop (all): the owner's choice, nothing comes back.
    for n in (1, 3):
        m.run[n].update(game=sleeper(), host=sleeper(), wanted=True)
    m.stop_all()
    check('stop all: wanted.json empty', wanted_file() == [], wanted_file())

    # Leftovers.
    d1 = os.path.join(manager.LOGS, 'server1')
    d2 = os.path.join(manager.LOGS, 'server2')
    for d in (d1, d2):
        os.makedirs(d, exist_ok=True)
    old = sleeper()
    time.sleep(0.5)
    with open(os.path.join(d1, 'pids.txt'), 'w') as f:  # written after the process started: a real leftover
        f.write('%d\n%d\n' % (old.pid, os.getpid()))
    reused = sleeper()
    with open(os.path.join(d2, 'pids.txt'), 'w') as f:
        f.write('%d\n' % reused.pid)
    t = time.time() - 600
    os.utime(os.path.join(d2, 'pids.txt'), (t, t))  # written before this process started: its number given out again
    m.clear_leftovers()
    time.sleep(0.5)
    check('leftover started before its list: stopped', old.poll() is not None)
    check('a number given out again: left alone', reused.poll() is None)
    check('the manager itself: left alone (we are still here)', True)
    check('the lists are gone', not os.path.exists(os.path.join(d1, 'pids.txt'))
          and not os.path.exists(os.path.join(d2, 'pids.txt')))
    reused.kill()
    m.close_local_page()
    print('%d failed' % len(FAILS))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
