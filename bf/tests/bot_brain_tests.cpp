// The bots' senses and choices (bot_brain.h): what a bot may see, hear and do, checked without the game.
// Build (no game, no SDK): clang++ -std=c++20 -I bf/src bf/tests/bot_brain_tests.cpp -o bot_brain_tests
#include "bot_brain.h"

#include <cstdio>

using namespace bf1943::botbrain;

namespace {
int failures = 0, checks = 0;
void Check(bool ok, const char* what) {
  ++checks;
  if (!ok) {
    std::printf("FAIL %s\n", what);
    ++failures;
  }
}
// A target `dist` metres off at `deg` degrees to the bot's side (0 straight ahead), at eye height.
Bearing At(float dist, float deg, float up_deg = 0) {
  Bearing b;
  b.dist = dist, b.off_h = std::fabs(deg) * kPi / 180, b.off_v = up_deg * kPi / 180;
  return b;
}
}  // namespace

int main() {
  for (int level = 0; level <= 3; ++level) {
    const Tuning t = ForDifficulty(level);
    Cues still, moving, firing;
    moving.moving = true;
    firing.firing = true;
    // Behind: nothing at all, whatever it does (no level sees behind itself).
    Check(VisualRate(t, At(5, 180), firing) == 0, "behind, firing, 5 m: not seen");
    Check(VisualRate(t, At(20, 120), moving) == 0, "120 degrees off, moving: not seen");
    Check(ViewZone(t, At(30, 179), false) == Zone::kNone, "behind is no zone");
    // The cone's edge: the corner of the eye sees movement, never a still soldier.
    Check(VisualRate(t, At(20, 70), still) == 0, "70 degrees off, still: not seen");
    Check(VisualRate(t, At(20, 70), moving) > 0, "70 degrees off, moving: noticed");
    // In front: seen, sooner up close, sooner moving or firing.
    const float near_rate = VisualRate(t, At(10, 0), still), far_rate = VisualRate(t, At(80, 0), still);
    Check(near_rate > 0 && far_rate > 0 && near_rate > far_rate * 2, "nearer is spotted sooner");
    Check(VisualRate(t, At(40, 0), firing) > VisualRate(t, At(40, 0), still) * 2, "gunfire draws the eye");
    Check(VisualRate(t, At(40, 0), still) > VisualRate(t, At(40, 40), still), "the middle of the view is quicker");
    // Out of range: a soldier past the view range is not seen; a vehicle further.
    Check(VisualRate(t, At(t.view_range + 5, 0), firing) == 0, "past the view range: not seen");
    Cues tank;
    tank.vehicle = true;
    Check(VisualRate(t, At(t.view_range + 5, 0), tank) > 0, "a vehicle past a soldier's range: seen");
    // Vertical: straight overhead (far) is out of the cone.
    Check(VisualRate(t, At(40, 0, 80), moving) == 0, "80 degrees up: not seen");
    // Spotting takes time: never a full spot within a quarter second at 30 m standing still in the middle.
    Check(VisualRate(t, At(30, 0), still) * 0.25f < 1.0f, "no spot in one look at 30 m");
    // Reaction: never instant; a surprise is slower than an expected enemy.
    Check(ReactionDelay(t, 1.0f, 0.0f) >= 0.15f, "a reaction of 0.15 s at the least");
    Check(ReactionDelay(t, 1.0f, 0.5f) > ReactionDelay(t, 0.0f, 0.5f), "surprise is slower");
    // Aim: the error settles but never under its floor; a moving target keeps it higher.
    float e = AcquireError(t, 1.5f);
    Check(e > t.aim_error, "turning far adds to the first error");
    for (int i = 0; i < 40; ++i) e = SettleError(t, e, 0.25f, false, false);
    Check(e >= t.aim_floor * 0.999f, "never under the floor");
    Check(SettleError(t, 0.0f, 0.25f, true, false) > SettleError(t, 0.0f, 0.25f, false, false), "a moving target's sway");
    // The sway: bigger on a moving target or while moving, never more than about 1 m at 40 m for a regular bot.
    Check(SwayFloor(t, true, true) > SwayFloor(t, false, false), "moving sways more");
    Check(level == 0 || SwayFloor(t, true, true) * 1.4f * 40.0f < 1.2f, "regular and up: the sway at 40 m under 1.2 m");
    // Hearing gives suspicion only.
    Check(HearLevel(1.0f, 70.0f) <= kHearCap && HearLevel(1.0f, 70.0f) < 1.0f, "a sound never spots");
    Check(HearLevel(80.0f, 70.0f) == 0, "out of earshot");
  }
  // Difficulty: higher levels notice and react sooner and aim better, the cone stays a soldier's.
  for (int level = 0; level < 3; ++level) {
    const Tuning a = ForDifficulty(level), b = ForDifficulty(level + 1);
    Check(b.detect_time < a.detect_time && b.reaction_min < a.reaction_min && b.aim_error < a.aim_error,
          "each level sooner and steadier");
    Check(b.fov_h < kPi * 0.75f, "no level's cone passes 135 degrees");
  }
  // Weapons.
  Kit support;  // Thompson, grenade, bazooka, wrench
  support.automatic = true, support.grenade = 1, support.at = 2, support.repair = 3;
  Kit assault;  // Garand, grenade, rifle grenade, bayonet
  assault.grenade = 1, assault.gl = 2;
  Kit specialist;  // Springfield, explosive pack, pistol, knife
  specialist.sniper = true, specialist.expack = 1, specialist.pistol = 2;
  const int full[4] = {5, 6, 3, 2}, none[4] = {0, 0, 0, 0};
  Check(ChooseWeapon(support, Kind::kArmor, 60, full, false, false, false, true).kind == 0, "a tank: the bazooka");
  Check(ChooseWeapon(assault, Kind::kArmor, 60, full, false, false, false, true).kind == 1, "a tank: the rifle grenade");
  Check(ChooseWeapon(specialist, Kind::kArmor, 60, full, false, false, false, true).slot < 0,
        "a tank far off: the specialist has nothing that hurts it");
  Check(ChooseWeapon(specialist, Kind::kArmor, 6, full, true, false, false, true).kind == 3,
        "a tank close, from behind: the explosive pack");
  Check(ChooseWeapon(support, Kind::kArmor, 60, none, false, false, false, true).slot < 0, "no rockets left: nothing");
  Check(ChooseWeapon(support, Kind::kArmor, 60, full, false, false, false, false).slot < 0, "equipment off: nothing");
  Check(ChooseWeapon(support, Kind::kInfantry, 30, full, false, false, false, true).slot == 0, "a soldier: the gun");
  Check(ChooseWeapon(specialist, Kind::kInfantry, 8, full, false, false, false, true).slot == 2, "close: the pistol");
  Check(ChooseWeapon(assault, Kind::kInfantry, 15, full, false, false, true, true).kind == 2,
        "lost behind cover close by: a grenade");
  // Plans.
  const Tuning t = ForDifficulty(1);
  Situation tank;
  tank.target = Kind::kArmor, tank.can_hurt = false, tank.dist = 40, tank.armor_sees_me = true;
  Check(ChoosePlan(t, tank, 0.5f) == Plan::kAvoid, "a tank it cannot hurt, near: out of its way");
  Situation fight;
  fight.dist = 30;
  Check(ChoosePlan(t, fight, 0.5f) == Plan::kFight, "one soldier, nothing coming its way: fight");
  Situation pressed = fight;
  pressed.under_fire = 0.9f;
  Check(ChoosePlan(t, pressed, 0.1f) == Plan::kCover, "under fire: cover");
  Situation outnumbered = fight;
  outnumbered.enemies = 3, outnumbered.friends = 0;
  Check(ChoosePlan(t, outnumbered, 0.2f) == Plan::kRetreat, "three on one: back");
  Check(!Pursue(t, 2.0f, 30.0f, 3, false, 0.0f), "no chase into several enemies");
  Check(!Pursue(t, t.memory + 1, 10.0f, 1, false, 0.0f), "no chase after the memory is gone");
  std::printf("%d checks, %d failures\n", checks, failures);
  return failures ? 1 : 0;
}
