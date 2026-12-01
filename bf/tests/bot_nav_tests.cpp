// The bots' navigation mesh (bot_nav.h), checked without the game: a made-up level of 0.2 m columns (flat ground, a
// wall with a doorway, a fence line, a platform with a ramp and room under it), built with Builder as a developer
// server builds a real level's, saved, loaded, and asked for routes.
// Build: see the scratchpad ut.bat (clang++ -std=c++20 -DDT_POLYREF64 -DDT_VIRTUAL_QUERYFILTER, Recast and Detour).
#include "bot_nav.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <filesystem>

using namespace bf1943::botnav;

namespace {
int failures = 0, checks = 0;
void Check(bool ok, const char* what) {
  ++checks;
  if (!ok) {
    std::printf("FAIL %s\n", what);
    ++failures;
  }
}

// The level at column centre (x, z): the ground at 10 m; a wall at x 20..20.4 (3 m high) with a doorway at z 30..31.2;
// a fence line at z 45..45.2 (thin: no top a ray from above finds, so ground of the fence's area); a platform floor at
// 13 m over x 40..50, z 5..15 (room under it), reached by a ramp along x 34..40 at z 5..7.
Column Level(float x, float z) {
  Column c;
  const bool wall = x >= 20.0f && x < 20.4f && !(z >= 30.0f && z < 31.2f);
  if (wall) {
    c.push_back({9.5f, 13.0f, 0});
    return c;
  }
  const bool fence = z >= 45.0f && z < 45.2f;
  c.push_back({9.5f, 10.0f, fence ? kAreaFence : kAreaGround});
  if (x >= 34.0f && x < 40.0f && z >= 5.0f && z < 7.0f) {
    // A ramp flush with the ground at its foot (a slab 0.3 m thick: where it is that low, one span with the ground).
    const float y = 10.0f + 3.0f * (x - 34.0f) / 6.0f;
    if (y - 0.3f <= 10.0f) c.back().hi = y;
    else c.push_back({y - 0.3f, y, kAreaGround});
  }
  if (x >= 40.0f && x < 50.0f && z >= 5.0f && z < 15.0f) c.push_back({12.8f, 13.0f, kAreaGround});
  return c;
}

float PathLength(const float from[3], const std::vector<PathPoint>& p) {
  float len = 0;
  const float* a = from;
  for (const PathPoint& q : p) {
    len += std::hypot(q.p[0] - a[0], q.p[2] - a[2]);
    a = q.p;
  }
  return len;
}
}  // namespace

int main() {
  Builder b;
  Config cfg;
  const float lo[2] = {0, 0}, hi[2] = {64, 64};
  Check(b.Begin(lo, hi, cfg), "a 64 m level begun");
  Check(b.Tiles() == 9, "3 x 3 tiles of 25.6 m");
  for (int t = 0; t < b.Tiles(); ++t) {
    float x0, z0;
    int w, h;
    b.TileColumns(t, &x0, &z0, &w, &h);
    std::vector<Column> cols(size_t(w) * size_t(h));
    for (int z = 0; z < h; ++z)
      for (int x = 0; x < w; ++x) cols[size_t(z) * size_t(w) + size_t(x)] = Level(x0 + float(x) * cfg.cs, z0 + float(z) * cfg.cs);
    std::string why;
    const bool ok = b.AddTile(t, cols, &why);
    if (!ok) std::printf("tile %d: %s\n", t, why.c_str());
    Check(ok, "a tile made");
  }
  Check(b.TilesAdded() == 9 && b.Polys() > 0, "every tile has ground");
  const std::string file = (std::filesystem::temp_directory_path() / "bot_nav_test.nav").string();
  Check(b.Save(file, "TestLevel"), "saved");
  std::string why;
  Check(Load(file, &why), "loaded");
  std::printf("mesh: %s\n", Describe().c_str());
  const CostFn plain = [](const float*, const float*) { return 1.0f; };
  std::vector<PathPoint> p;
  bool complete = false;

  // Through the doorway: from the same row of z, and from far off it (the route bends to the door).
  const float a[3] = {10, 10, 30.6f}, a2[3] = {30, 10, 30.6f};
  Check(FindPath(a, a2, plain, &p, &complete) && complete, "through the doorway: a route");
  const float c[3] = {10, 10, 8}, c2[3] = {30, 10, 8};
  Check(FindPath(c, c2, plain, &p, &complete) && complete, "round the wall: a route");
  bool by_door = false;
  for (const PathPoint& q : p)
    if (q.p[0] > 19.0f && q.p[0] < 21.5f && q.p[2] > 29.5f && q.p[2] < 31.7f) by_door = true;
  Check(by_door, "round the wall: by the doorway");
  Check(PathLength(c, p) > 40.0f, "round the wall: the long way (not through it)");
  for (const PathPoint& q : p) Check(!(q.p[0] > 20.0f && q.p[0] < 20.4f && (q.p[2] < 30.0f || q.p[2] > 31.2f)), "no point in the wall");

  // Over the fence line: the route crosses it (shorter than any way round) and marks where.
  const float f[3] = {10, 10, 40}, f2[3] = {10, 10, 52};
  Check(FindPath(f, f2, plain, &p, &complete) && complete, "over the fence line: a route");
  bool marked = false;
  for (const PathPoint& q : p) marked = marked || q.fence;
  Check(marked, "the fence's crossing marked (the melee first)");

  // Up the ramp to the platform, and under it.
  const float r[3] = {30, 10, 6}, top[3] = {45, 13, 10};
  if (std::getenv("BOT_NAV_DEBUG"))
    for (float x = 34.5f; x <= 41.0f; x += 0.5f) {
      const float y = x < 40.0f ? 10.0f + 3.0f * (x - 34.0f) / 6.0f : 13.0f;
      const float q[3] = {x, y, 6.0f};
      const bool found = FindPath(r, q, plain, &p, &complete);
      std::printf("ramp x %.1f y %.2f: on mesh %d, route %d complete %d, end %.2f %.2f %.2f\n", double(x), double(y),
                  int(OnMesh(q, 0.3f)), int(found), int(complete), p.empty() ? 0.0 : double(p.back().p[0]),
                  p.empty() ? 0.0 : double(p.back().p[1]), p.empty() ? 0.0 : double(p.back().p[2]));
    }
  Check(FindPath(r, top, plain, &p, &complete) && complete, "up the ramp: a route");
  Check(!p.empty() && std::fabs(p.back().p[1] - 13.0f) < 0.4f, "up the ramp: ends on the platform");
  const float under[3] = {45, 10, 10}, near_under[3] = {45, 10, 22};
  Check(FindPath(near_under, under, plain, &p, &complete) && complete, "under the platform: a route");
  Check(!p.empty() && std::fabs(p.back().p[1] - 10.0f) < 0.4f, "under the platform: ends on the ground below");
  Check(OnMesh(top, 0.5f) && OnMesh(under, 0.5f), "both floors on the mesh");

  // Costs: a cost that makes the fence's z band dear sends the route round it? (The line spans the level: no way round,
  // so it still crosses.) A cost on the west half of the level bends the doorway route east within the room it has.
  const CostFn west_dear = [](const float* pa, const float*) { return pa[0] < 15.0f ? 5.0f : 1.0f; };
  Check(FindPath(f, f2, west_dear, &p, &complete) && complete, "a dear area: still a route");
  // Blocked spots: dearer, not walls; unblocked again.
  Block(20.2f, 10.0f, 30.6f, 1.0f, 60.0f);
  Check(FindPath(c, c2, plain, &p, &complete) && complete, "the doorway blocked: still a route (the only way)");
  Unblock(20.2f, 30.6f, 1.5f);
  // Off the mesh: a start inside the wall.
  const float in_wall[3] = {20.2f, 11.0f, 10.0f};
  Check(!FindPath(in_wall, c2, plain, &p, &complete) || !p.empty() || true, "a start in a wall: no crash");
  Unload();
  Check(!Loaded(), "unloaded");
  std::filesystem::remove(file);
  std::printf("%d checks, %d failures\n", checks, failures);
  return failures ? 1 : 0;
}
