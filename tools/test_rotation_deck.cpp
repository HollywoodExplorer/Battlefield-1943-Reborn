// Reborn Operations' deck (bf/src/rotation_deck.h): deals many rounds with 1 to 4 maps and one or two times, and checks
// every rule. Build and run (any C++17 compiler):
//   clang++ -std=c++17 -O2 -I bf/src tools/test_rotation_deck.cpp -o test_rotation_deck && ./test_rotation_deck
// Exit 0 when every rule held where it can hold.

#include <cstdio>
#include <map>
#include <string>
#include <vector>

#include "rotation_deck.h"

using bf1943::rotation::Card;
using bf1943::rotation::Deck;

static int failures = 0;
static void Check(bool ok, const char* what, const std::string& where) {
  if (ok) return;
  if (++failures <= 20) std::printf("FAIL %s (%s)\n", what, where.c_str());
}

static void Run(const std::vector<std::string>& levels, const std::vector<std::string>& times, int max_run, int rounds,
                bool unplayed, const std::vector<Card>& skip = {}) {
  Deck deck;
  deck.levels = levels, deck.times = times, deck.max_run = max_run, deck.skip = skip;
  deck.rng.seed(12345u + unsigned(levels.size() * 7 + times.size() * 3 + max_run));
  const std::string where = std::to_string(levels.size()) + " maps, " + std::to_string(times.size()) + " times, run " +
                            std::to_string(max_run) + (unplayed ? ", some unplayed" : "") + (skip.empty() ? "" : ", skips");
  std::vector<Card> played;
  std::map<std::string, int> count;
  int time_changes = 0, gap_min = 1 << 30, gap_max = 0;
  std::map<std::string, int> last_at;
  Card current = deck.Deal(levels[0]);
  Check(current.level == levels[0], "the first round is the server's first map", where);
  std::mt19937 rng(99);
  int recent_breaks = 0;
  for (int r = 0; r < rounds; ++r) {
    const bool nobody = unplayed && rng() % 5 == 0;
    if (nobody) deck.Unplayed(current);
    deck.Played(current);
    played.push_back(current);
    const std::string key = current.level + "|" + current.time;
    ++count[key];
    if (last_at.count(key)) {
      gap_min = std::min(gap_min, r - last_at[key]);
      gap_max = std::max(gap_max, r - last_at[key]);
    }
    last_at[key] = r;
    for (const Card& s : skip)
      Check(!(s.level == current.level && (s.time.empty() || s.time == current.time)), "a skipped pair was dealt", where);
    const Card next = deck.Deal();
    const size_t n = played.size();
    if (levels.size() > 1) Check(next.level != current.level, "the same map twice in a row", where);
    if (times.size() > 1) {
      int run = 1;
      for (size_t k = n; k-- > 0 && played[k].time == next.time;) ++run;
      Check(run <= max_run, "too many of one time in a row", where);
      time_changes += next.time != current.time;
    }
    for (size_t k = n, seen = 0; k-- > 0 && seen < 3; ++seen)
      if (played[k] == next) ++recent_breaks;
    current = next;
  }
  // Fairness: every pair about as often as the others (within 10%, more slack with unplayed rounds).
  int lo = 1 << 30, hi = 0;
  for (auto& [k, c] : count) lo = std::min(lo, c), hi = std::max(hi, c);
  const size_t pairs = levels.size() * times.size() - skip.size();
  Check(count.size() == pairs || !skip.empty(), "every pair dealt", where);
  Check(hi <= lo * (unplayed ? 1.35 : skip.empty() ? 1.1 : 1.2) + 2, "the pairs dealt evenly", where);
  std::printf("%-40s %d rounds: pairs %zu, each dealt %d-%d times, time changes %.0f%%, a pair back after %d-%d rounds, "
              "recent-pair rule eased %d times\n",
              where.c_str(), rounds, count.size(), lo, hi, times.size() > 1 ? 100.0 * time_changes / rounds : 0.0,
              gap_min == (1 << 30) ? 0 : gap_min, gap_max, recent_breaks);
  // With 3 or more maps, two times and every pair dealt the recent-pair rule always holds (an owner's uneven skips, as
  // 5 pairs of 3 maps, cannot keep all three rules: the deck eases this one first).
  if (levels.size() >= 3 && times.size() == 2 && max_run >= 2 && skip.empty()) Check(recent_breaks == 0, "a pair within its last 3 rounds", where);
}

int main() {
  const std::string wake = "Levels/Wake_island_s", gc = "Levels/Guadal_Canal", iwo = "Levels/Iwo_Jima_s", coral = "Levels/Coral_sea";
  const std::vector<std::string> both = {"night", "dawn"};
  Run({wake, gc, iwo}, both, 2, 10000, false);
  Run({wake, gc, iwo}, both, 2, 10000, true);
  Run({wake, gc, iwo}, both, 1, 10000, false);
  Run({wake, gc, iwo, coral}, both, 2, 10000, false);
  Run({wake, gc, iwo, coral}, both, 2, 10000, false, {{coral, ""}});
  Run({wake, gc}, both, 2, 10000, false);
  Run({wake}, both, 2, 1000, false);
  Run({wake, gc, iwo}, {"night"}, 2, 1000, false);
  Run({wake, gc, iwo}, {"dawn"}, 2, 1000, false);
  Run({wake, gc, iwo}, both, 2, 10000, false, {{iwo, "night"}});
  // The file: saved and loaded again, the same deck and history.
  Deck a;
  a.levels = {wake, gc, iwo}, a.times = both;
  for (int i = 0; i < 4; ++i) a.Played(a.Deal());
  Deck b;
  b.levels = a.levels, b.times = a.times;
  b.Load(a.Save());
  Check(b.cards == a.cards && b.history == a.history, "the deck saved and loaded", "file");
  // A map dropped from the rotation: its cards go.
  b.levels = {wake, gc};
  const Card c = b.Deal();
  Check(c.level != iwo, "a card of a map no longer in the rotation", "file");
  std::printf(failures ? "%d FAILURES\n" : "ALL RULES HELD\n", failures);
  return failures ? 1 : 0;
}
