"""The server manager's Reborn Operations settings (server/manager.py, 1 Dec 2026), with no server started.

Checks: a new server is Classic; a server.json saved as Night Ops or Daybreak (0.4.8 to 0.4.8.5) reads as Reborn
Operations of that time only; Reborn Operations with both times; the game server's and the host's command lines (the
rotation's times, style and Coral Sea left out by default, never started on it; --event and the pair file); a Classic
server gets none of them.

    python -I tools/test_manager_reborn_ops.py
"""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = tempfile.mkdtemp(prefix='bf-reborn-ops-test-')
os.environ['BF_SERVER_DATA'] = DATA
sys.path.insert(0, os.path.join(ROOT, 'server'))
import manager  # noqa: E402

FAILS = []


def check(what, ok, detail=''):
    print('%s  %s%s' % ('PASS' if ok else 'FAIL', what, '' if ok else '   ' + str(detail)[:500]))
    if not ok:
        FAILS.append(what)


def server(**fields):
    return manager.clean_config({'servers': [dict({'name': 'Test', 'maps': ['wake', 'guadalcanal', 'iwo']}, **fields)]})['servers'][0]


def commands(entry):
    m = manager.Manager.__new__(manager.Manager)
    m.cfg = manager.clean_config({'servers': [entry]})
    m.flags = {'official': False, 'night_ops': True, 'main_backend': False}
    game, host, env, directory = manager.Manager.commands(m, 1)
    return game, host, directory


s = server()
check('a new server is Classic', s['event'] == '' and not s['night'] and not s['daybreak'], s)
s = server(night=True)
check('an old Night Ops server.json: Reborn Operations, nights only', s['event'] == 'reborn_ops' and s['times'] == ['night']
      and s['night'] and not s['daybreak'], s)
s = server(daybreak=True)
check('an old Daybreak server.json: Reborn Operations, dawns only', s['event'] == 'reborn_ops' and s['times'] == ['dawn']
      and s['daybreak'] and not s['night'], s)
s = server(event='reborn_ops', times=['dawn', 'night'], rotation='alternate')
check('Reborn Operations with both times (in their order) and the alternating rotation',
      s['times'] == ['night', 'dawn'] and s['rotation'] == 'alternate' and not s['night'] and not s['daybreak'], s)
s = server(event='reborn_ops', times=[], rotation='nonsense')
check('no time ticked: both; an unknown rotation: the deck', s['times'] == ['night', 'dawn'] and s['rotation'] == 'deck', s)

game, host, directory = commands(server(event='reborn_ops', maps=['coral', 'wake', 'iwo']))
joined = ' '.join(game)
check("the game server: the rotation's times and style", '--bf_rotation_times=night,dawn' in game and
      '--bf_rotation_style=deck' in game, joined)
check('Coral Sea sits Reborn Operations out by default, and the server never starts on it',
      '--bf_rotation_skip=coral' in game and '-level Levels/Wake_island_s' in joined and
      '--bf_map_rotation=wake,iwo,coral' in game, joined)
check('the host: --event reborn_ops, its times and the pair file',
      host[host.index('--event') + 1] == 'reborn_ops' and host[host.index('--times') + 1] == 'night,dawn' and
      host[host.index('--event-file') + 1] == os.path.join(directory, 'user', 'rotation_event.txt'), host)
check('no --night or --daybreak any more', '--night' not in host and '--daybreak' not in host, host)
game, host, directory = commands(server(event='reborn_ops', maps=['coral', 'wake'], event_coral=True, times=['night']))
check('Coral Sea in its rounds when the owner says so; nights only',
      '--bf_rotation_skip=coral' not in game and '--bf_rotation_times=night' in game and
      '-level Levels/Coral_sea' in ' '.join(game), ' '.join(game))
game, host, directory = commands(server())
check('a Classic server: no rotation times, no event', not any(a.startswith('--bf_rotation_') for a in game) and
      '--event' not in host, (game, host))

print('%d FAILED: %s' % (len(FAILS), ', '.join(FAILS)) if FAILS else 'ALL PASSED')
sys.exit(1 if FAILS else 0)
