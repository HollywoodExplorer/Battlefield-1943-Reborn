// The pilot's plan v2 (developer builds): what the test match's server (bots.cpp PilotTick) sends the player's game
// (dev_pad.cpp) once a server tick over UDP, turned there into the controller's input. Both are built together, so a
// datagram of another size or version is dropped.
#pragma once

#include <cstdint>

namespace bf1943::pilot {

struct PilotPlanV2 {
  uint8_t version = 2;
  uint8_t alive = 0;
  uint16_t buttons = 0;  // bot_pilot_course.h Button bits: jump crouch sprint reload fire ads b
  uint16_t step = 0;     // the course's step + 1; 0: the bots' brain plans
  uint8_t raw_look = 0;  // 1: look_x, look_y are the right stick as is; 0: the aim errors steer it
  uint8_t request = 0;  // 1: end this life (the game's suicide command), a course's respawn near a spot; 11 or 12:
                        // play for team 1 (the US) or 2 (Japan), the spot's side (the game's selectTeam, then a new life)
  float forward = 0, strafe = 0, yaw_error = 0, pitch_error = 0, look_x = 0, look_y = 0;
  uint8_t fire = 0, sprint = 0, ads = 0, b = 0;  // the brain's (as plan v1): fire when on target, sprint forward
};
static_assert(sizeof(PilotPlanV2) == 36, "plan v2's layout is the wire format");

}  // namespace bf1943::pilot
