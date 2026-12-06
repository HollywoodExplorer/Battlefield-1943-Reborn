// The pilot's vehicle test map (the user, 6 Dec 2026: a custom test map, so every vehicle test has room): Wake Island's
// sea levelled into a 400 m strip, 40 m wide, at 225 m (the water is at 215), at x = -400 from z = -500 to -100 (between
// the two carriers, 250 m or more from each: no land within 25 m of it), the base's own objects, flags, trees, bushes and
// rocks gone, the playable area the whole heightfield. Each side's jeep and tank at its south end, facing up it (yaw 0:
// +z), and a landing craft in the water beside it. Built with the map editor's own file code (map_file.cpp):
//
//   clang++ -std=c++20 -I bf/src -I sdk/src-bf/thirdparty/tomlplusplus/include tools/pilot_courses/make_range_map.cpp \
//       bf/src/map_file.cpp -x c bf/third_party/miniz/miniz.c -o <scratch>/make_range_map
//   <scratch>/make_range_map tools/pilot_courses/maps/pilot_range.bfmap
#include <cstdio>

#include "map_file.h"

int main(int argc, char** argv) {
  if (argc != 2) return std::fprintf(stderr, "usage: make_range_map <out.bfmap>\n"), 2;
  using namespace bf1943::maps;
  Map m;
  m.id = "pilot_range";
  m.name = "Pilot range";
  m.description = "The bot pilot's vehicle tests: a 400 m strip on the sea, each side's vehicles at its south end.";
  m.author = "bot pilot";
  m.base = "wake_island_s";
  m.keep_base_objects = m.keep_base_flags = m.keep_base_trees = m.keep_base_bushes = m.keep_base_rocks = false;
  m.area = {{-1000, 0, -1000}, {1000, 0, -1000}, {1000, 0, 1000}, {-1000, 0, 1000}};
  constexpr double kX = -400, kZ0 = -500, kZ1 = -100, kY = 225, kHalfWidth = 20;
  for (double z = kZ0; z <= kZ1 + 1e-6; z += 25) {
    Stroke s;
    s.shape = "level", s.pos = {kX, kY, z}, s.radius = kHalfWidth, s.amount = 1, s.hardness = 0.9, s.square = true;
    m.terrain.push_back(s);
  }
  const struct {
    const char* type;
    const char* team;
    double x;
  } vehicles[] = {{"willys-mb", "us", -412}, {"kurogane", "japan", -404}, {"m4-sherman", "us", -394},
                  {"type97-chiha", "japan", -384}};
  for (const auto& v : vehicles) {
    Vehicle s;
    s.type = v.type, s.team = v.team, s.pos = {v.x, kY, kZ0 + 20}, s.rot = {0, 0, 0};
    m.vehicles.push_back(s);
  }
  Vehicle boat;
  boat.type = "lcvp-landingcraft", boat.team = "us", boat.pos = {kX - 45, 215, kZ0 + 20}, boat.rot = {0, 0, 0};
  m.vehicles.push_back(boat);
  m.camera = {kX, kY + 40, kZ0 - 40};
  if (const std::string why = Unsound(m); !why.empty()) return std::fprintf(stderr, "not a sound map: %s\n", why.c_str()), 1;
  std::string why;
  if (!Save(argv[1], m, &why)) return std::fprintf(stderr, "not saved: %s\n", why.c_str()), 1;
  std::printf("saved %s: %zu strokes, %zu vehicles\n", argv[1], m.terrain.size(), m.vehicles.size());
  return 0;
}
