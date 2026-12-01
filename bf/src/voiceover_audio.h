// The first start's narrator (TekRantGaming, 1 Dec 2026: his recorded voice lines for the language page and every
// onboarding screen, in all six languages): one MP3 line at a time on the Game sound device. A new line, or Stop,
// cuts the one before at once, so only the current screen's line is ever heard. The lines are decoded on a thread of
// their own (the SDK's FFmpeg MP3 decoder, as the weather's sounds are), so a page change never waits for one.
// game_menu_voiceover.inc chooses the line for each screen; the music under it is lowered there (MusicDuck).
#pragma once

#include <filesystem>
#include <string>

namespace bf1943::voiceover {

// Plays `mp3` from its start at `gain` (0 to 1), cutting any line that plays or is being read. `tag` names it in the
// log ("fr/display_settings"). With a gain of 0 nothing is opened (a muted game stays silent) unless `even_silent`
// (tests: the stream plays at 0, so its start, length and end are real).
void Play(const std::filesystem::path& mp3, const std::string& tag, float gain, bool even_silent = false);
// Stops the line (nothing when none plays); `why` goes in the log.
void Stop(const char* why);
// A line is being read or is still sounding. Logs a line's natural end once.
bool Active();
// The tag of the line that plays (empty when none).
std::string Playing();
// The playing line's gain, at once.
void SetGain(float gain);

}  // namespace bf1943::voiceover
