// Battlefield 1943 Reborn, SDK v0.11+ port (phase 5): v0.10's rex/graphics/util/draw.h (see rex/graphics/compat.h).
//
// v0.10's draw_util is rex::gpu::draw_state in v0.11 (gpu/xenos/draw_state.h, in rexgpu-xenos-base). Two names
// changed (ViewportInfo, DoesCoverageDependOnAlpha), and the host viewport takes the driver's gpu.xenos settings.
#pragma once

#include <cstdint>

#include "gpu/xenos/draw_state.h"
#include <rex/graphics/compat.h>
#include <rex/system/interfaces/graphics.h>

namespace rex::graphics::draw_util {

using namespace ::rex::gpu::draw_state;
using ViewportInfo = ::rex::gpu::draw_state::HostViewport;

inline bool DoesCoverageDependOnAlpha(::rex::xenos::reg::RB_COLORCONTROL rb_colorcontrol) {
  return ::rex::gpu::draw_state::IsCoverageAlphaDependent(rb_colorcontrol);
}

// The bfnative driver's settings, which exist while its command processor runs. When the title terminates, the
// driver stops (bfnative_graphics() then returns null) while the renderer's thread may still be in a draw it was
// handed: an empty viewport then, which DrawPath skips (ally-0486, 30 Nov 2026: a SIGSEGV on quit, 1 run in 9 on the
// ROG Ally and 2 in ~30 for horizon-0486, "IGraphicsSystem::xenos_settings (this=0x0)" from DrawInternal in a core
// dump; on Linux Steam stops a game with SIGTERM, so a player's quit from Steam could end in a crash report).
inline void GetHostViewportInfo(const ::rex::xenos::RegisterFile& regs, uint32_t draw_resolution_scale_x,
                                uint32_t draw_resolution_scale_y, bool origin_bottom_left, uint32_t x_max,
                                uint32_t y_max, bool allow_reverse_z,
                                ::rex::xenos::reg::RB_DEPTHCONTROL normalized_depth_control,
                                bool convert_z_to_float24, bool full_float24_in_0_to_1,
                                bool pixel_shader_writes_depth, ViewportInfo& viewport_info_out) {
  ::rex::system::IGraphicsSystem* graphics = ::rex::system::bfnative_graphics();
  const ::rex::gpu::XenosSettings* settings = graphics ? graphics->xenos_settings() : nullptr;
  if (!settings) {
    viewport_info_out = ViewportInfo{};
    return;
  }
  ::rex::gpu::draw_state::GetHostViewport(*settings, regs,
                                          draw_resolution_scale_x, draw_resolution_scale_y, origin_bottom_left,
                                          x_max, y_max, allow_reverse_z, normalized_depth_control,
                                          convert_z_to_float24, full_float24_in_0_to_1, pixel_shader_writes_depth,
                                          viewport_info_out);
}

}  // namespace rex::graphics::draw_util
