"""Relay bench for server/gmhost.py (srv-0486): how much latency, jitter and CPU the GameManager host's Python relay
adds to every game packet at a full server's packet rates, with no game running.

Two processes:
  host  : python -I bench_relay.py host --server-dir <package>/server [--botshare <grid>] [--seconds S]
          A real gmhost.GameHost on 127.0.0.71:18900, its game server at 127.0.0.72:18901 (the load process), N tickets
          expected. Every 5 s: the loop's lateness (a 2 ms sleeper: p50/p99/max over the window) and the process's CPU.
          --botshare: at 15 s, a real BotShare.upload of that file runs on the loop (the official servers' hand-off).
  load  : python -I bench_relay.py load [--players 64] [--up 30] [--down 10] [--seconds S] [--size 120]
          N fake players on 127.0.0.73 (EA tunnel + link: INIT, hello, roster ack, then unreliable game datagrams at
          --up a second) and the stand-in game server on 127.0.0.72:18901 (each player's datagrams at --down a second,
          sent in a burst every 1/60 s tick as the game does). Measures each packet's trip through the host both ways:
          p50/p99/max and lost share, every 5 s and at the end.
Both use perf_counter (system-wide on Windows and Linux), so trip times across the two processes are comparable.
"""
import argparse
import asyncio
import os
import struct
import sys
import time

HOST = ('127.0.0.71', 18900)
SERVER = ('127.0.0.72', 18901)
CLIENT_IP = '127.0.0.73'
TICKET = 'bench%03d'


def pct(xs, p):
    if not xs:
        return float('nan')
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p / 100.0 * len(xs)))]


# ---------------------------------------------------------------- host process
async def host_main(a):
    sys.path.insert(0, os.path.abspath(a.server_dir))
    import gmhost
    host = await gmhost.start(HOST, SERVER, 4242, 7, 'bench host', None)
    for i in range(a.players):
        host.expect(TICKET % i, 1000 + i, 'Bench%02d' % i, 0x0009000000001000 + i, '')
    lags, cpu0, t0 = [], time.process_time(), time.perf_counter()
    stop = t0 + a.seconds

    async def lag_probe():
        while True:
            s = time.perf_counter()
            await asyncio.sleep(0.002)
            lags.append((time.perf_counter() - s - 0.002) * 1000)

    async def botshare():
        await asyncio.sleep(15)
        import tempfile, shutil
        d = tempfile.mkdtemp(prefix='bench_botshare_')
        os.makedirs(os.path.join(d, 'outbox'))
        name = 'Wake_Island.%d.grid' % int(time.time() * 1000)
        shutil.copy(a.botshare, os.path.join(d, 'outbox', name))

        class W:
            async def drain(self):
                pass
        bs = gmhost.BotShare(d, [], lambda t: print('host: ' + t, flush=True))
        s = time.perf_counter()
        print('host: bot data upload starts (%s)' % name, flush=True)
        task = asyncio.get_running_loop().create_task(bs.upload(name, lambda obj: None, W()))
        await asyncio.sleep(0)
        print('host: upload task started after %.0f ms' % ((time.perf_counter() - s) * 1000), flush=True)
        await asyncio.sleep(1)
        task.cancel()
        shutil.rmtree(d, ignore_errors=True)

    asyncio.get_running_loop().create_task(lag_probe())
    if a.botshare:
        asyncio.get_running_loop().create_task(botshare())
    window_cpu, window_t = cpu0, t0
    while time.perf_counter() < stop:
        await asyncio.sleep(5)
        now, cpu = time.perf_counter(), time.process_time()
        w, lags[:] = lags[:], []
        print('host %5.1f s: %d joined; loop late p50 %.2f p99 %.2f max %.1f ms; CPU %.1f%% of a core' % (
            now - t0, host.player_count(), pct(w, 50), pct(w, 99), max(w) if w else 0,
            100 * (cpu - window_cpu) / (now - window_t)), flush=True)
        window_cpu, window_t = cpu, now
    print('host done: CPU %.1f%% of a core over %.0f s' % (100 * (time.process_time() - cpu0) / (time.perf_counter() - t0),
                                                           time.perf_counter() - t0), flush=True)


# ---------------------------------------------------------------- load process
LINK, CONTROL = 1, 7


def tunnel(subs):
    heads = b''.join(struct.pack('>H', (len(d) << 4) | port) for port, d in subs)
    body = heads + b''.join(d for _, d in subs)
    return struct.pack('>H', len(body)) + body


def subs_of(data):
    heads, at, hb = [], 2, 0
    while at + 2 <= len(data):
        h = struct.unpack_from('>H', data, at)[0]
        heads.append((h >> 4, h & 15))
        at += 2
        hb += h >> 4
        if at + hb >= len(data):
            break
    out = []
    for n, port in heads:
        out.append((port, data[at:at + n]))
        at += n
    return out


def i32(v):
    return struct.pack('>I', (v + 0x80000000) & 0xFFFFFFFF)


class Player(asyncio.DatagramProtocol):
    def __init__(self, i, stats, a):
        self.i, self.stats, self.a = i, stats, a
        self.transport, self.conn = None, False
        self.host_rel = 0x100 - 1   # the host's last reliable seq seen
        self.rel = 0x100            # our next reliable seq
        self.unrel = 0
        self.seq = 0
        self.ready = False

    def connection_made(self, t):
        self.transport = t
        t.sendto(tunnel([(CONTROL, b'\0' + struct.pack('>I', 0xB0000000 + self.i) + b'\1'),
                         (LINK, struct.pack('>II', 1, 0xC0000000 + self.i))]), HOST)

    def reliable(self, data):
        self.transport.sendto(tunnel([(LINK, struct.pack('>II', self.rel, self.host_rel) + data + b'\x06')]), HOST)
        self.rel += 1

    def datagram_received(self, data, addr):
        now = time.perf_counter()
        for port, sub in subs_of(data):
            if port != LINK or len(sub) < 8:
                continue
            seq_word, ack = struct.unpack_from('>II', sub)
            seq = seq_word & 0x0FFFFFFF
            if seq == 2 and not self.conn:  # CONN: hello with our ticket
                self.conn = True
                t = (TICKET % self.i).encode()
                self.reliable(b'\x01' + b'\x80' + b'\x00\x01' + i32(len(t)) + t)
            elif seq >= 0x100:
                if seq == self.host_rel + 1:
                    self.host_rel = seq
                    body = sub[8:]
                    if len(body) > 2 and body[-1] & 0x3F == 6 and body[0] == 1 and body[1] == 0x80 + 3:
                        self.reliable(b'\x01' + bytes([0x80 + 4]))  # roster ack (after the joiner's blob)
                        self.ready = True
            elif seq >= 0x80:
                payload = sub[8:]
                if len(payload) >= 1 + 1 + 14 and payload[-1] & 0x3F == 7:
                    body = payload[1:-1]
                    i, n, sent = struct.unpack_from('>HId', body)
                    self.stats['down'].append((now - sent) * 1000)
                    self.stats['down_n'] += 1

    def send_game(self):
        body = struct.pack('>HId', self.i, self.seq, time.perf_counter()).ljust(self.a.up_size, b'\x55')
        self.seq += 1
        word = 0x80 + (self.unrel & 0x7F)
        self.unrel += 1
        self.transport.sendto(tunnel([(LINK, struct.pack('>II', word, self.host_rel) + b'\x00' + body + b'\x07')]),
                              HOST)
        self.stats['up_sent'] += 1


class Server(asyncio.DatagramProtocol):
    def __init__(self, stats):
        self.stats, self.peers, self.transport = stats, {}, None  # addr -> [player id, next seq]

    def connection_made(self, t):
        self.transport = t

    def datagram_received(self, data, addr):
        now = time.perf_counter()
        body = data[2:2 + struct.unpack_from('>H', data)[0]]
        i, n, sent = struct.unpack_from('>HId', body)
        self.stats['up'].append((now - sent) * 1000)
        self.stats['up_n'] += 1
        if addr not in self.peers:
            self.peers[addr] = [i, 0]

    def tick(self, a, owed):
        for addr, p in self.peers.items():
            owed[addr] = owed.get(addr, 0.0) + a.down / 60.0
            while owed[addr] >= 1.0:
                owed[addr] -= 1.0
                body = struct.pack('>HId', p[0], p[1], time.perf_counter()).ljust(a.down_size, b'\xAA')
                p[1] += 1
                self.transport.sendto(struct.pack('>H', len(body)) + body, addr)
                self.stats['down_sent'] += 1


async def load_main(a):
    loop = asyncio.get_running_loop()
    stats = {'up': [], 'down': [], 'up_n': 0, 'down_n': 0, 'up_sent': 0, 'down_sent': 0}
    _, server = await loop.create_datagram_endpoint(lambda: Server(stats), local_addr=SERVER)
    players = []
    for i in range(a.players):
        _, p = await loop.create_datagram_endpoint(lambda i=i: Player(i, stats, a), local_addr=(CLIENT_IP, 0))
        players.append(p)
        await asyncio.sleep(0.01)
    t0 = time.perf_counter()
    while not all(p.ready for p in players) and time.perf_counter() - t0 < 15:
        await asyncio.sleep(0.05)
    print('load: %d of %d players joined in %.1f s' % (sum(p.ready for p in players), len(players),
                                                      time.perf_counter() - t0), flush=True)
    start = time.perf_counter()
    nxt_tick, owed = start, {}
    up_period = 1.0 / a.up
    nxt_up = [start + up_period * k / len(players) for k in range(len(players))]
    report_at, all_up, all_down = start + 5, [], []
    sent0 = (0, 0)
    while time.perf_counter() - start < a.seconds:
        now = time.perf_counter()
        if now >= nxt_tick:
            server.tick(a, owed)
            nxt_tick += 1 / 60.0
        for k, p in enumerate(players):
            if now >= nxt_up[k]:
                p.send_game()
                nxt_up[k] += up_period
        if now >= report_at:
            u, d = stats['up'], stats['down']
            stats['up'], stats['down'] = [], []
            all_up += u
            all_down += d
            print('load %5.1f s: up %d (p50 %.2f p99 %.2f max %.1f ms), down %d (p50 %.2f p99 %.2f max %.1f ms)' % (
                now - start, len(u), pct(u, 50), pct(u, 99), max(u) if u else 0, len(d), pct(d, 50), pct(d, 99),
                max(d) if d else 0), flush=True)
            report_at += 5
        await asyncio.sleep(0.0005)
    await asyncio.sleep(0.5)
    all_up += stats['up']
    all_down += stats['down']
    lost_up = 1 - stats['up_n'] / max(1, stats['up_sent'])
    lost_down = 1 - stats['down_n'] / max(1, stats['down_sent'])
    print('load total: %d players, up %d a second each, down %d; up p50 %.2f p99 %.2f p99.9 %.2f max %.1f ms, lost %.3f%%;'
          ' down p50 %.2f p99 %.2f p99.9 %.2f max %.1f ms, lost %.3f%%' % (
              a.players, a.up, a.down, pct(all_up, 50), pct(all_up, 99), pct(all_up, 99.9), max(all_up or [0]),
              100 * lost_up, pct(all_down, 50), pct(all_down, 99), pct(all_down, 99.9), max(all_down or [0]),
              100 * lost_down), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('role', choices=['host', 'load'])
    ap.add_argument('--server-dir', default='')
    ap.add_argument('--players', type=int, default=64)
    ap.add_argument('--up', type=float, default=30)
    ap.add_argument('--down', type=float, default=10)
    ap.add_argument('--up-size', type=int, default=60)
    ap.add_argument('--down-size', type=int, default=160)
    ap.add_argument('--seconds', type=float, default=60)
    ap.add_argument('--botshare', default='')
    a = ap.parse_args()
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    asyncio.run(host_main(a) if a.role == 'host' else load_main(a))


if __name__ == '__main__':
    main()
