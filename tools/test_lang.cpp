// bf/src/lang.cpp's own logic: the user_language values, the PC's language from LANG (Linux), capitals of accented
// text, the look up and a translation whose {} fields do not fit. Built with a stand in for rex/logging.h:
//   clang++ -std=c++23 -DBF_LANG_TEST -Itools/test_stub -Ibf/src tools/test_lang.cpp bf/src/lang.cpp -o test_lang
#include <cstdio>
#include <cstdlib>
#include <string>

#include "lang.h"

using namespace bf1943;

static int fails = 0;
static void Expect(bool ok, const char* what) {
  if (!ok) std::printf("FAIL %s\n", what), ++fails;
}

int main() {
  // user_language: English 1, Japanese 2, German 3, French 4, Spanish 5, Italian 6; back and forth.
  for (int i = 0; i < lang::kCount; ++i)
    Expect(lang::FromGameValue(lang::GameValue(lang::Lang(i))) == lang::Lang(i), "GameValue round trip");
  Expect(lang::GameValue(lang::Lang::kJapanese) == 2 && lang::GameValue(lang::Lang::kFrench) == 4, "game values");
  Expect(lang::FromCode("de_DE.UTF-8") == lang::Lang::kGerman && lang::FromCode("pt_BR") == lang::Lang::kEnglish,
         "codes");
#if !defined(_WIN32)
  setenv("LC_ALL", "", 1), setenv("LC_MESSAGES", "", 1), setenv("LANG", "es_MX.UTF-8", 1);
  Expect(lang::SystemLanguage() == lang::Lang::kSpanish, "LANG es_MX -> Spanish");
#endif
  Expect(lang::Upper("caf\xC3\xA9 stra\xC3\x9F" "e \xC5\x93uvre") == "CAF\xC3\x89 STRASSE \xC5\x92UVRE", "Upper");
  Expect(lang::Upper("\xE6\x97\xA5\xE6\x9C\xAC") == "\xE6\x97\xA5\xE6\x9C\xAC", "Upper leaves Japanese");
  Expect(lang::NeedsWideFont("\xE6\x97\xA5") && !lang::NeedsWideFont("D\xC3\xA9j\xC3\xA0 \xC2\xB7 vu"), "wide");
  // Look up: English as it is; French from the table.
  lang::SetCurrent(lang::Lang::kEnglish);
  Expect(std::string(TR("QUIT")) == "QUIT", "English as written");
  lang::SetCurrent(lang::Lang::kFrench);
  Expect(std::string(TR("QUIT")) != "QUIT", "French QUIT translated");
  Expect(std::string(TR("no such key, ever")) == "no such key, ever", "unknown text unchanged");
  Expect(TRF("STEP {} OF {}", 1, 8).find('1') != std::string::npos, "TRF formats");
  // A pattern whose fields do not fit its arguments never throws.
  Expect(lang::F("{} and {}", 1) == "{} and {}", "bad pattern falls back");
  lang::SetCurrent(lang::Lang::kJapanese);
  Expect(lang::NeedsWideFont(TR("SETTINGS")), "Japanese SETTINGS is Japanese");
  std::printf(fails ? "%d failure(s)\n" : "OK\n", fails);
  return fails ? 1 : 0;
}
