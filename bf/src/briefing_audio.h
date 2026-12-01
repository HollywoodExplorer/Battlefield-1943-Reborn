// The voice-over of the "Two ways to play" briefing (game_menu_briefing.inc): one WAV played once on the Game sound
// device, under the master volume, from any point of it; its position read back from the stream, so the page's
// captions and pictures follow the sound itself (TekRantGaming, 1 Dec 2026: the page "can't be skipped until its
// voice-over audio has finished playing").
#pragma once

#include <filesystem>

namespace bf1943::briefing_audio {

// The file's length in seconds (read once; 0 when it is not there or not a WAV SDL reads).
double Length(const std::filesystem::path& wav);
// Plays the file from `from` seconds at `gain` (0 to 1). False when it cannot (no file, no sound device): the page
// then keeps time by the clock instead.
bool Play(const std::filesystem::path& wav, double from, float gain);
// Stops it (nothing when it is not playing).
void Stop();
// Whether a stream is open (playing, or played to its end and not stopped yet).
bool Open();
// Seconds into the file heard so far: where the stream has got to (from + what the device has taken). -1 when no
// stream is open.
double Position();
void SetGain(float gain);

}  // namespace bf1943::briefing_audio
