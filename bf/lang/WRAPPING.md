# Wrapping our player-facing strings for translation (lang.h)

Repository: `F:\lang6` (branch `lang-0486` of 1943 Reborn, a static recompilation of Battlefield 1943 for PC). Our own
menus (launcher, settings, server browser, pause, pop-ups) are C++ drawing with Dear ImGui draw lists in `bf/src`.
They are being translated into French, German, Italian, Spanish and Japanese. The mechanism is done
(`bf/src/lang.h`, read it first); the job is to mark every player-facing English string in the files you are given.

## What to do

1. Read `bf/src/lang.h`. The macros:
   - `TR("English text")` returns the text in the player's language (`const char*`). Use it where the text is drawn
     or put into something that is drawn. The literal must be written directly inside `TR(` ... `)` (adjacent
     literals and `\xC2\xB7` escapes are fine) so `tools/lang_tool.py` can find it.
   - `TRF("pattern with {} fields", args...)` returns a formatted `std::string` (std::format syntax). Use it for any
     player-facing sentence built from pieces: `fmt::format("STEP {} OF {}", a, b)` -> `TRF("STEP {} OF {}", a, b)`;
     `"YOU'RE ALL SET, " + Upper(name)` -> `TRF("YOU'RE ALL SET, {}", Upper(name))`;
     `std::to_string(n) + " players"` -> `TRF("{} players", n)`. One sentence = one key, so translators can reorder.
     Plural forms: if the code already picks "1 player" vs "n players", keep both as separate keys.
   - `N_("English text")` marks a literal kept in a table, array or struct (e.g. `static constexpr Row kRows[] =
     {{"GAME FILES", "YOUR COPY OF THE GAME"}, ...}` -> `{{N_("GAME FILES"), N_("YOUR COPY OF THE GAME")}, ...}`),
     and `TR(kRows[i].name)` where it is drawn or measured. `TR()` also takes a runtime `const char*` or
     `std::string` (it looks the text up; unknown text comes back unchanged).
2. `.inc` files are included inside `class GameMenu` in `game_menu.cpp`, which already includes `lang.h`. A `.cpp`
   file needs `#include "lang.h"` (with the other quoted includes).
3. Measure and draw the same text: if the code measures a string (TextWidth, SpacedWidth, GameTextWidth,
   WrappedHeight, PromptsWidth) and then draws it, both must get the translated text. Translate once into a local
   (`const std::string label = TR("...");`) when it is used several times.
4. Where the code upper-cases at run time it uses `Upper(...)` (now UTF-8 aware); keep that. Do not add
   `std::toupper` on translated text.

## What to wrap

Everything a player can read in our menus and pop-ups: titles, headings, row names, help text, buttons and prompt
labels (`Cue{..., "Back"}`), chips, captions, status lines (`"NOT CHECKED"`, `"UP TO DATE"`), error messages shown on
screen, tooltips, setting option names (`{"Off", "off"}`: wrap the first, the shown label, never the second, the
stored value), table headers, empty-list notes, confirmation questions, the On/Off/Yes/No words.

## What NOT to wrap (leave exactly as is)

- Log lines (`REXLOG_*`), comments, assertions, anything written to files or sent to a server or GitHub
  (the bug report's fields that go into a GitHub issue stay English).
- Settings keys and values, cvar names and values, file and folder names, URLs, command lines, JSON keys,
  environment variables, identifiers and any string compared or used as a key in logic (if a string is shown AND
  compared, wrap only at the point where it is drawn, never where it is stored or compared).
- Names: player names, server names, map names (Wake Island, Iwo Jima, Guadalcanal, Coral Sea), product and brand
  names standing alone (1943 Reborn, Battlefield 1943 Reborn, TRG Studios, Discord, Steam, GitHub, Xbox,
  PlayStation, NVIDIA...), version numbers, key names standing alone ("Enter", "Esc", "F1"), and strings that are
  only numbers or symbols. A sentence that merely CONTAINS such a name is still wrapped whole.
- `game_menu_language.inc`, `lang.h`, `lang.cpp`, `lang_strings.inc` (done already).
- Developer-only text inside `#if defined(BF_DEV_TOOLS)` blocks or `BF_DEV_*` paths (test aids): leave English.
- Text the server or the news feed sends (news articles, server messages, maintenance titles from the backend,
  What's new / changelog ENTRIES): content, not ours to translate. The page chrome around it IS wrapped.

## Layout

Translations run up to about 40% longer than English (German), and Japanese is shorter but taller. Do not redesign
anything. Where a label sits in a fixed width (a button, a chip, a column, a tab) and the code already has a
shrink-to-fit (`kit::Heading`'s max_w, a `std::min` scale), keep it working with the translated text. Where a
sentence was split by hand into fixed lines (`line1`, `line2`, `line3`), join it into one key and draw it with the
wrapping helper already used nearby (`kit::Wrapped` / `Wrapped`) at the same place and width, if that is a small
local change; otherwise keep the split and wrap each line. List in your report any place you think a longer
translation will overflow (file:line and why).

## Rules

- Change nothing else: no behaviour, no layout numbers, no renames, no reformatting of untouched lines, keep the
  comments. Keep the file's style (2 spaces, 120 columns).
- Only edit the files you were given. Do not build (another process uses the build folder) and do not commit.
- When done, run `python -X utf8 tools/lang_tool.py extract` from `F:\lang6` (it lists keys into
  `bf/lang/keys.json`; ignore that file's churn) and make sure your files' keys appear (search keys.json for a few).
- Report: how many strings you wrapped per file, anything you deliberately left English and why, any place where you
  were unsure, and the overflow risks.
