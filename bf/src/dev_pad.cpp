// Developer aid (BF_DEV_TOOLS builds only): a scripted virtual controller for unattended runs. When BF_DEV_PAD is
// set, the game gets an input system with only this pad in it, so a real controller (maybe TekRantGaming's hands) never
// mixes in, and no window focus is needed: the driver answers whether or not the window is active.
//
//   BF_DEV_PAD=<seconds>:<button>,<seconds>:<button>,...   seconds count from the game's first pad read; each press
//   is held for 0.2 seconds, or <button>/<seconds> holds it longer. Buttons: start back a b x y up down left right
//   lb rb lt rt ls rs, and the left stick held fully over: lsr lsl lsu lsd (right, left, up, down; walk tests).
//
// Same script format as Sneak King's dev_pad.cpp, but as an input driver (no title addresses): the runtime calls it
// for XamInputGetState and GetCapabilities; SDK v0.11+ makes the keystrokes from the button changes itself.

#if defined(BF_DEV_TOOLS)

#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <memory>
#include <mutex>
#include <string>
#include <utility>
#include <vector>

#include <array>
#include <span>
#include <string_view>

#include <rex/driver.h>
#include <rex/driver_context.h>
#include <rex/driver_module.h>
#include <rex/driver_registration.h>
#include <rex/hid/input_driver.h>
#include <rex/hid/pad.h>
#include <rex/logging.h>
#include <rex/module.h>

#include "bot_pilot_course.h"
#include "bot_pilot_plan.h"

namespace bf1943 {
void GameCommand(const std::string& name, const std::string& args);  // auto_join.cpp: as the game's menu sends it
}
#if defined(_WIN32)
#include <winsock2.h>
#else
#include <arpa/inet.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>
#endif
#include <algorithm>
#include <cmath>

namespace bf1943 {
namespace {

struct Press {
  double at;
  uint32_t buttons;  // XInput button bits, plus 0x10000 left trigger, 0x20000 right trigger, 0x3C0000 left stick
  double hold;
};

struct Button {
  const char* name;
  uint32_t mask;
  uint16_t vk;  // VK_PAD_* (v0.10 made its keystrokes; v0.11's input system makes them from the state)
};

constexpr Button kButtons[] = {
    {"up", 0x0001, 0x5810},   {"down", 0x0002, 0x5811}, {"left", 0x0004, 0x5812},  {"right", 0x0008, 0x5813},
    {"start", 0x0010, 0x5814}, {"back", 0x0020, 0x5815}, {"ls", 0x0040, 0x5816},    {"rs", 0x0080, 0x5817},
    {"lb", 0x0100, 0x5805},   {"rb", 0x0200, 0x5804},   {"a", 0x1000, 0x5800},     {"b", 0x2000, 0x5801},
    {"x", 0x4000, 0x5802},    {"y", 0x8000, 0x5803},    {"lt", 0x10000, 0x5806},   {"rt", 0x20000, 0x5807},
    {"lsr", 0x40000, 0},      {"lsl", 0x80000, 0},      {"lsu", 0x100000, 0},      {"lsd", 0x200000, 0},
};

std::vector<Press> ParseScript(const std::string& s) {
  std::vector<Press> presses;
  size_t pos = 0;
  while (pos < s.size()) {
    const size_t comma = s.find(',', pos);
    const std::string item = s.substr(pos, comma == std::string::npos ? std::string::npos : comma - pos);
    const size_t colon = item.find(':');
    if (colon != std::string::npos) {
      std::string name = item.substr(colon + 1);
      double hold = 0.2;
      const size_t slash = name.find('/');
      if (slash != std::string::npos) {
        hold = std::atof(name.substr(slash + 1).c_str());
        name = name.substr(0, slash);
      }
      uint32_t mask = 0;
      for (const Button& b : kButtons) {
        if (name == b.name) mask = b.mask;
      }
      if (mask) {
        presses.push_back({std::atof(item.substr(0, colon).c_str()), mask, hold});
      } else {
        REXLOG_WARN("BF dev pad: unknown button '{}'", name);
      }
    }
    if (comma == std::string::npos) break;
    pos = comma + 1;
  }
  return presses;
}

// SDK v0.11+: an input driver ("devpad") in a module of the program's own (DevPadModule, App::OnRegisterModules); the
// app selects it alone (hid.drivers) when BF_DEV_PAD is set. The input system makes the keystrokes from its state.
class DevPadDriver final : public rex::hid::IInputDriver {
 public:
  DevPadDriver() {
    const char* script = std::getenv("BF_DEV_PAD");
    presses_ = ParseScript(script ? script : "");
    REXLOG_INFO("BF dev pad: {} scripted presses, real pads ignored for this run", presses_.size());
  }

  std::string_view GetName() const override { return "devpad"; }
  rex::Result<void> Initialize(rex::IDriverContext&) override { return {}; }
  void Shutdown() override {}
  uint64_t GetDeviceRevision() const override { return 1; }

  void EnumerateDevices(std::vector<rex::hid::PadDevice>& out) override {
    rex::hid::PadDevice device;
    device.id = kId;
    device.name = "BF dev pad";
    out.push_back(std::move(device));
  }

  rex::Result<rex::hid::PadState> GetDeviceState(rex::hid::PadDeviceID id) override {
    if (id != kId) return std::unexpected(rex::Error(rex::ErrorCategory::kNotFound, "not the dev pad"));
    std::lock_guard<std::mutex> lock(mutex_);
    if (++state_reads_ % 300 == 1) REXLOG_INFO("BF dev pad: state read {}", state_reads_);
    const uint32_t buttons = Update();
    rex::hid::PadState state;
    state.buttons = uint16_t(buttons);
    state.left_trigger = (buttons & 0x10000) ? 255 : 0;
    state.right_trigger = (buttons & 0x20000) ? 255 : 0;
    state.thumb_lx = int16_t((buttons & 0x40000) ? 32767 : (buttons & 0x80000) ? -32768 : 0);
    state.thumb_ly = int16_t((buttons & 0x100000) ? 32767 : (buttons & 0x200000) ? -32768 : 0);
    Pilot(state);
    return state;
  }

  rex::Result<rex::hid::PadCapabilities> GetDeviceCapabilities(rex::hid::PadDeviceID id) override {
    if (id != kId) return std::unexpected(rex::Error(rex::ErrorCategory::kNotFound, "not the dev pad"));
    rex::hid::PadCapabilities caps;
    caps.supported.buttons = 0xF3FF;
    caps.supported.left_trigger = 0xFF;
    caps.supported.right_trigger = 0xFF;
    caps.supported.thumb_lx = caps.supported.thumb_ly = caps.supported.thumb_rx = caps.supported.thumb_ry =
        int16_t(0xFFC0);
    caps.motors.left_motor = caps.motors.right_motor = 0xFFFF;
    return caps;
  }

  rex::Result<void> SetDeviceVibration(rex::hid::PadDeviceID id, const rex::hid::PadVibration&) override {
    if (id != kId) return std::unexpected(rex::Error(rex::ErrorCategory::kNotFound, "not the dev pad"));
    return {};
  }

 private:
  static constexpr rex::hid::PadDeviceID kId{0xBF1943};

  // The script's buttons at this moment.
  // BF_BOT_PILOT=<port> (bots.cpp PilotTick): the test server's plan for this player's soldier, as a controller would
  // give it. The left stick moves, the right stick turns toward the plan's aim in proportion to how far off it is,
  // RT fires, LT aims down the sights, the left stick's click sprints. BF_BOT_PILOT_TURN=<gain>[,<yaw sign>,<pitch
  // sign>] tunes the turn (default 2.5,1,1).
  // Plan v2 (bot_pilot_plan.h). Step 0: the brain's plan, as above. A course's step: its buttons and its right stick
  // as given (raw_look), each button through kPadFor.
  using Plan = bf1943::pilot::PilotPlanV2;
  static constexpr std::pair<uint16_t, uint16_t> kPadFor[] = {
      {bf1943::pilot::kJump, 0x1000},    // A
      {bf1943::pilot::kCrouch, 0x0080},  // the right stick's click (a toggle: run try-btn-rs, 4 Dec 2026)
      {bf1943::pilot::kSprint, 0x0040},  // the left stick's click
      // ponytail: X as reload is the game's layout but unconfirmed (nothing to see with a full magazine); phase 2's
      // magazine count confirms it.
      {bf1943::pilot::kReload, 0x4000},
      {bf1943::pilot::kB, 0x2000},       // B: the knife, enter and exit
  };
  void Pilot(rex::hid::PadState& state) {
    static const int port = [] {
      const char* v = std::getenv("BF_BOT_PILOT");
      return v && *v ? std::atoi(v) : 0;
    }();
    if (!port) return;
    if (!pilot_open_) {
      pilot_open_ = true;
#if defined(_WIN32)
      WSADATA wsa;
      WSAStartup(MAKEWORD(2, 2), &wsa);
#endif
      pilot_sock_ = socket(AF_INET, SOCK_DGRAM, 0);
      sockaddr_in at{};
      at.sin_family = AF_INET, at.sin_port = htons(uint16_t(port)), at.sin_addr.s_addr = htonl(0x7F000001);
      if (bind(pilot_sock_, reinterpret_cast<sockaddr*>(&at), sizeof(at)) != 0)
        REXLOG_WARN("BF bot pilot: port {} could not be bound", port);
#if defined(_WIN32)
      u_long nonblocking = 1;
      ioctlsocket(pilot_sock_, FIONBIO, &nonblocking);
#else
      fcntl(pilot_sock_, F_SETFL, O_NONBLOCK);
#endif
      const char* t = std::getenv("BF_BOT_PILOT_TURN");
      if (t && *t) std::sscanf(t, "%f,%f,%f", &turn_gain_, &yaw_sign_, &pitch_sign_);
      REXLOG_INFO("BF bot pilot: the controller follows the plans on port {} (turn {} {} {})", port, turn_gain_,
                  yaw_sign_, pitch_sign_);
    }
    Plan plan{};
    bool got = false;
    for (int n; (n = int(recv(pilot_sock_, reinterpret_cast<char*>(&plan), int(sizeof(plan)), 0))) > 0;) {
      if (n == int(sizeof(plan)) && plan.version == 2) {
        plan_ = plan, got = true;
      } else if (!bad_plan_logged_) {
        bad_plan_logged_ = true;
        REXLOG_WARN("BF bot pilot: a plan of {} bytes (version {}) dropped: the server's build is another", n,
                    n > 0 ? int(plan.version) : 0);
      }
    }
    if (got) plan_at_ = std::chrono::steady_clock::now();
    const auto now = std::chrono::steady_clock::now();
    if (now - plan_at_ > std::chrono::milliseconds(500)) return;
    if ((plan_.request == 11 || plan_.request == 12) && now >= request_next_) {  // a course's spot is that side's
      request_next_ = now + std::chrono::seconds(10);
      bf1943::GameCommand("selectTeam", std::to_string(plan_.request - 10));
      if (plan_.alive) suicide_at_ = now + std::chrono::seconds(2);  // as the pause's Change Team does
      REXLOG_INFO("BF bot pilot: the test course's spot is team {}'s: playing for it", plan_.request - 10);
    }
    if (suicide_at_ != std::chrono::steady_clock::time_point{} && now >= suicide_at_) {
      suicide_at_ = {};
      bf1943::GameCommand("suicide", "");
    }
    if (!plan_.alive) {
      // Dead: the deploy screen. A deploys at its default spawn point; without it the soldier never came back and the
      // game dropped the idle player ~10 min later (overnight runs of 2 Dec 2026: no round played to its end). A test
      // course's server spawns the pilot near its spot itself (bot_pilot.cpp): A only if that has not happened in 15 s.
      if (dead_since_ == std::chrono::steady_clock::time_point{}) dead_since_ = now;
      const bool course_spawns = plan_.step && now - dead_since_ < std::chrono::seconds(15);
      if (!course_spawns && std::chrono::duration_cast<std::chrono::milliseconds>(now.time_since_epoch()).count() % 2000 < 200)
        state.buttons |= 0x1000;
      return;
    }
    dead_since_ = {};
    if (plan_.request == 1 && now >= request_next_) {  // a course's respawn: the game's own suicide command
      request_next_ = now + std::chrono::seconds(3);
      bf1943::GameCommand("suicide", "");
      REXLOG_INFO("BF bot pilot: a new life asked by the test course");
    }
    const auto stick = [](float v) { return int16_t(std::lround(std::clamp(v, -1.0f, 1.0f) * 32767.0f)); };
    state.thumb_lx = stick(plan_.strafe), state.thumb_ly = stick(plan_.forward);
    state.thumb_rx = stick(plan_.raw_look ? plan_.look_x : plan_.yaw_error * turn_gain_ * yaw_sign_);
    state.thumb_ry = stick(plan_.raw_look ? plan_.look_y : plan_.pitch_error * turn_gain_ * pitch_sign_);
    if (plan_.step) {  // a course's step: its buttons as they are
      for (const auto& [bit, pad] : kPadFor)
        if (plan_.buttons & bit) state.buttons |= pad;
      if (plan_.buttons & bf1943::pilot::kFire) state.right_trigger = 255;
      if (plan_.buttons & bf1943::pilot::kAds) state.left_trigger = 255;
      return;
    }
    if (plan_.fire && std::fabs(plan_.yaw_error) < 0.12f) state.right_trigger = 255;
    if (plan_.ads) state.left_trigger = 255;
    if (plan_.sprint && plan_.forward > 0.5f) state.buttons |= 0x0040;  // the left stick's click
    if (plan_.b) state.buttons |= 0x2000;
  }
#if defined(_WIN32)
  SOCKET pilot_sock_ = INVALID_SOCKET;
#else
  int pilot_sock_ = -1;
#endif
  bool pilot_open_ = false;
  Plan plan_{};
  bool bad_plan_logged_ = false;
  std::chrono::steady_clock::time_point dead_since_{}, request_next_{}, suicide_at_{};
  std::chrono::steady_clock::time_point plan_at_{};
  float turn_gain_ = 2.5f, yaw_sign_ = 1.0f, pitch_sign_ = 1.0f;

  uint32_t Update() {
    const auto now = std::chrono::steady_clock::now();
    if (!started_) {
      started_ = true;
      start_ = now;
    }
    const double t = std::chrono::duration<double>(now - start_).count();
    uint32_t buttons = 0;
    for (const Press& p : presses_) {
      if (t >= p.at && t < p.at + p.hold) buttons |= p.buttons;
    }
    if (buttons != last_) {
      REXLOG_INFO("BF dev pad: {:.1f} s buttons {:05X}", t, buttons);
      last_ = buttons;
    }
    return buttons;
  }

  std::vector<Press> presses_;
  std::mutex mutex_;
  bool started_ = false;
  std::chrono::steady_clock::time_point start_;
  uint32_t last_ = 0;
  uint32_t state_reads_ = 0;
};

std::unique_ptr<rex::IDriver> CreateDevPad() { return std::make_unique<DevPadDriver>(); }

constexpr std::array<rex::DriverRegistration, 1> kDrivers = {
    rex::DriverRegistration{rex::DriverType::kInput, "devpad", {}, &CreateDevPad}};

class DevPadProvider final : public rex::IModule, public rex::IDriverModule {
 public:
  REX_MODULE_SERVES(::rex::IDriverModule)
  std::string_view GetName() const override { return "bf1943-devpad"; }
  rex::Result<void> Connect(rex::IInterfaceFactory&) override { return {}; }
  void Disconnect() override {}
  rex::Result<void> Init() override { return rex::Ok(); }
  void Shutdown() override {}
  rex::IInterface* QueryInterface(std::string_view name, uint32_t version) override {
    return rex::FindModuleInterface<rex::IDriverModule>(*this, name, version);
  }
  std::span<const rex::DriverRegistration> GetDrivers() const override { return kDrivers; }
};

}  // namespace

bool DevPadOn() {
  const char* script = std::getenv("BF_DEV_PAD");
  const char* pilot = std::getenv("BF_BOT_PILOT");
  return (script && *script) || (pilot && *pilot);
}

rex::IModule* DevPadModule() {
  static DevPadProvider provider;
  return DevPadOn() ? &provider : nullptr;
}

}  // namespace bf1943

#endif  // BF_DEV_TOOLS
