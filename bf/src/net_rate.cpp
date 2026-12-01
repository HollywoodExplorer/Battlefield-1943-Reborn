// How often a server sends each player the world (srv-0486, 30 Nov 2026; tickshake-0486.md section 2, the remote
// soldiers' lurch at 60 ticks).
//
// Every connection's sender is paced by sub_82744610(sender r3, byte rate r4, frequency f1), called through a vtable:
// with the sender's byte +292 set it takes the smaller of its own rate and frequency and the far end's (+256 bytes a
// second, +260 updates a second), keeps them at +276 / +280, makes a packet rate / frequency bytes (+268, at least 200,
// at most +232) and sends one every 1 / frequency seconds (+244).
//
// A dedicated server's own rate is Server.OutgoingFrequency, 15 a second, with 10240 B/s (the log's first line of
// each player's sender, run n1_r00: "own 10240 B/s at 15 a second ... sends ... 680 B a packet, every 66.7 ms"), and a
// player's game asks for Client.IncomingFrequency, 10 in Game.cfg, with 10240 B/s (sub_823AC800). On the Xbox, at 30
// ticks, 15 a second was an update every second tick; at 60 it is every fourth (or sixth at the player's 10), and
// between updates a remote soldier moved at about 0.82 of its speed and jumped the rest when one came (25 to 200 mm,
// tickshake-0486.md).
//
// Here a server sends at bf_net_update_rate: its own rate and what each player's game asked for are lifted to it, the
// byte rates in step so a packet holds as much as before. The player's game needs nothing new: it reads whatever
// comes, so games from before this get it too.
#include <algorithm>
#include <atomic>
#include <bit>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <mutex>
#include <set>

#include <fmt/format.h>
#include <rex/cvar.h>
#include <rex/hook.h>
#include <rex/logging.h>

REXCVAR_DECLARE(bool, server);  // server_mode.cpp
// 20 (srv-0486, 30 Nov 2026, runs n1_b00/b20/b30, 62 bots): the remote soldiers' lurches (a tick's step over half
// their speed) 2.2% of moving ticks at the game's 10, 0.7% at 20, 0.6% at 30; a player's download about 6 kB/s at 10,
// 16.5 at 30; 20 divides 60 ticks evenly (an update every third tick) and costs a 64 player server's host about two
// thirds of 30's upload.
REXCVAR_DEFINE_DOUBLE(bf_net_update_rate, 20.0, "BF1943",
                      "Dedicated server: updates a second sent to each player (the game asks for 10; 0 leaves what "
                      "each player's game asks for)");

namespace {
uint32_t U32(const uint8_t* base, uint32_t a) {
  return uint32_t(base[a]) << 24 | uint32_t(base[a + 1]) << 16 | uint32_t(base[a + 2]) << 8 | base[a + 3];
}
void StoreU32(uint8_t* base, uint32_t a, uint32_t v) {
  base[a] = uint8_t(v >> 24), base[a + 1] = uint8_t(v >> 16), base[a + 2] = uint8_t(v >> 8), base[a + 3] = uint8_t(v);
}
float F32(const uint8_t* base, uint32_t a) { return std::bit_cast<float>(U32(base, a)); }
void StoreF32(uint8_t* base, uint32_t a, float f) { StoreU32(base, a, std::bit_cast<uint32_t>(f)); }
}  // namespace

REX_EXTERN(__imp__sub_82744610);
REX_HOOK_RAW(sub_82744610) {
  const uint32_t sender = ctx.r3.u32;
  const bool server = REXCVAR_GET(server);
  const double want = REXCVAR_GET(bf_net_update_rate);
  bool lifted = false, lifted_own = false;
  float asked_hz = 0;
  uint32_t asked_bytes = 0;
  const bool on = server && want > 0 && std::isfinite(want) && want <= 120;
  const uint32_t own_bytes = ctx.r4.u32;
  const double own_hz = ctx.f1.f64;
  if (on && own_hz > 0 && own_hz < want) {  // the server's own: bytes a packet kept
    ctx.r4.u64 = uint32_t(std::min(double(own_bytes) / own_hz * want, 1048576.0));
    ctx.f1.f64 = want;
    lifted_own = true;
  }
  if (sender >= 0x10000 && base[sender + 292]) {
    asked_hz = F32(base, sender + 260), asked_bytes = U32(base, sender + 256);
    if (on && asked_hz > 0 && asked_hz < float(want)) {
      const double per_packet = double(asked_bytes) / asked_hz;  // bytes a packet as the player's game asked
      StoreF32(base, sender + 260, float(want));
      StoreU32(base, sender + 256, uint32_t(std::min(per_packet * want, 1048576.0)));
      lifted = true;
    }
  }
  __imp__sub_82744610(ctx, base);
  // Said once a sender before and once after the far end's caps are known (the first 128): what it was asked for and
  // what it now sends. BF_DEV_NET_RATE=1: every call.
  static std::mutex mutex;
  static std::set<uint64_t> told;  // (sender, whether the far end's caps were known): said once each
  static const bool every = [] {
    const char* v = std::getenv("BF_DEV_NET_RATE");
    return v && *v == '1';
  }();
  std::lock_guard lock(mutex);
  const uint64_t said = uint64_t(sender) << 1 | (base[sender + 292] ? 1u : 0u);
  if (!every && (told.size() >= 128 || !told.insert(said).second)) return;
  REXLOG_INFO("BF net rate: {} sender {:08X}: own {} B/s at {:.0f} a second{}; far end {} {} B/s at {:.1f}{}; sends {:.0f} "
              "B/s at {:.1f} a second, {} B a packet, every {:.1f} ms",
              server ? "server" : "player", sender, own_bytes, own_hz, lifted_own ? fmt::format(" (lifted to {:.0f})", want) : "",
              base[sender + 292] ? "asks" : "(none)", asked_bytes, asked_hz,
              lifted ? fmt::format(" (lifted to {:.0f})", want) : "", F32(base, sender + 276),
              F32(base, sender + 280), U32(base, sender + 268), F32(base, sender + 244) * 1000.0);
}
