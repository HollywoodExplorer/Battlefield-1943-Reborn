// The briefing's voice-over (briefing_audio.h): SDL's audio, as the menu music and the achievement chime are
// (game_music.cpp, achievement_toast.cpp), on a stream of its own.
#include "briefing_audio.h"

#include <algorithm>
#include <cstdint>
#include <mutex>
#include <string>

#include <SDL3/SDL.h>
#include <rex/logging.h>

#include "audio_devices.h"

namespace bf1943::briefing_audio {
namespace {
namespace fs = std::filesystem;

struct Wave {
  std::string file;
  SDL_AudioSpec spec{};
  Uint8* data = nullptr;
  Uint32 length = 0;
  int frame = 0;  // bytes per sample frame
  double BytesPerSecond() const { return double(spec.freq) * frame; }
};
std::mutex g_mutex;
Wave g_wave;
SDL_AudioStream* g_stream = nullptr;
double g_from = 0;      // where in the file this stream started (seconds)
Uint64 g_put = 0;       // bytes put into it

// The file decoded once (SDL reads WAV: PCM 16 bit here).
bool Load(const fs::path& wav) {
  const std::string key = wav.string();
  if (g_wave.data && g_wave.file == key) return true;
  if (g_wave.data) SDL_free(g_wave.data);
  g_wave = Wave{};
  std::error_code ec;
  if (!fs::exists(wav, ec)) return false;
  if (!SDL_WasInit(SDL_INIT_AUDIO) && !SDL_InitSubSystem(SDL_INIT_AUDIO)) {
    REXLOG_WARN("BF briefing: SDL's audio did not start ({})", SDL_GetError());
    return false;
  }
  const std::u8string path = wav.u8string();  // SDL's paths are UTF-8
  if (!SDL_LoadWAV(reinterpret_cast<const char*>(path.c_str()), &g_wave.spec, &g_wave.data, &g_wave.length)) {
    REXLOG_WARN("BF briefing: {} could not be read ({})", key, SDL_GetError());
    g_wave = Wave{};
    return false;
  }
  g_wave.file = key;
  g_wave.frame = int(SDL_AUDIO_BYTESIZE(g_wave.spec.format)) * std::max(1, g_wave.spec.channels);
  return true;
}
}  // namespace

double Length(const fs::path& wav) {
  std::lock_guard lock(g_mutex);
  if (!Load(wav) || g_wave.frame <= 0) return 0;
  return double(g_wave.length) / g_wave.BytesPerSecond();
}

bool Play(const fs::path& wav, double from, float gain) {
  std::lock_guard lock(g_mutex);
  if (g_stream) audio_devices::CloseStream(g_stream), g_stream = nullptr;
  if (!Load(wav) || g_wave.frame <= 0) return false;
  const double total = double(g_wave.length) / g_wave.BytesPerSecond();
  from = std::clamp(from, 0.0, total);
  g_stream = audio_devices::OpenStream(audio_devices::Role::kGame, g_wave.spec, nullptr, nullptr, "the briefing's voice-over");
  if (!g_stream) {
    REXLOG_WARN("BF briefing: no sound device for the voice-over ({}); the page keeps time by the clock", SDL_GetError());
    return false;
  }
  const Uint32 at = Uint32(from * g_wave.BytesPerSecond()) / Uint32(g_wave.frame) * Uint32(g_wave.frame);
  g_from = double(at) / g_wave.BytesPerSecond();
  g_put = g_wave.length - std::min(at, g_wave.length);
  SDL_SetAudioStreamGain(g_stream, std::clamp(gain, 0.0f, 1.0f));
  SDL_PutAudioStreamData(g_stream, g_wave.data + at, int(g_put));
  SDL_FlushAudioStream(g_stream);
  REXLOG_INFO("BF briefing: the voice-over plays from {:.1f} s of {:.1f} s (gain {:.2f})", g_from, total, gain);
  return true;
}

void Stop() {
  std::lock_guard lock(g_mutex);
  if (g_stream) audio_devices::CloseStream(g_stream), g_stream = nullptr;
}

bool Open() {
  std::lock_guard lock(g_mutex);
  return g_stream != nullptr;
}

double Position() {
  std::lock_guard lock(g_mutex);
  if (!g_stream || g_wave.frame <= 0) return -1;
  const int queued = std::max(0, SDL_GetAudioStreamQueued(g_stream));
  const Uint64 taken = g_put - std::min<Uint64>(g_put, Uint64(queued));
  return g_from + double(taken) / g_wave.BytesPerSecond();
}

void SetGain(float gain) {
  std::lock_guard lock(g_mutex);
  if (g_stream) SDL_SetAudioStreamGain(g_stream, std::clamp(gain, 0.0f, 1.0f));
}

}  // namespace bf1943::briefing_audio
