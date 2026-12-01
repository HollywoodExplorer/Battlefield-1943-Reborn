// Our menus in six languages: the current language, the string table and its look up (lang.h).
#include "lang.h"

#include <algorithm>
#include <array>
#include <atomic>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <set>
#include <string>
#include <unordered_map>

#include <rex/logging.h>

#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif

namespace bf1943::lang {

namespace {

struct Entry {
  const char* english;
  const char* text[kCount - 1];  // French, German, Italian, Spanish, Japanese; nullptr: not translated
};

// Made by tools/lang_tool.py gen from bf/lang/<code>.json: never edit by hand.
#include "lang_strings.inc"

std::atomic<int> g_current{int(Lang::kEnglish)};

const std::unordered_map<std::string_view, const Entry*>& Table() {
  static const std::unordered_map<std::string_view, const Entry*> table = [] {
    std::unordered_map<std::string_view, const Entry*> t;
    t.reserve(std::size(kStrings) * 2);
    for (const Entry& e : kStrings) t.emplace(e.english, &e);
    return t;
  }();
  return table;
}

#if defined(BF_DEV_TOOLS)
// A dev build names each text that has no translation in the current language, once (BF_DEV_LANG_MISSING=0: quiet).
void NoteMissing(std::string_view english, Lang l) {
  static const bool quiet = [] {
    const char* v = std::getenv("BF_DEV_LANG_MISSING");
    return v && *v == '0';
  }();
  if (quiet || english.empty()) return;
  static std::mutex m;
  static std::set<std::string> seen;
  std::lock_guard lock(m);
  std::string key = std::string(Code(l)) + "|" + std::string(english);
  if (!seen.insert(key).second) return;
  REXLOG_INFO("BF lang: no {} text for \"{}\"", Code(l), english);
}
#endif

const char* Lookup(std::string_view english) {
  const Lang l = Current();
  if (l == Lang::kEnglish || english.empty()) return nullptr;
  const auto& t = Table();
  const auto it = t.find(english);
  const char* out = it == t.end() ? nullptr : it->second->text[int(l) - 1];
#if defined(BF_DEV_TOOLS)
  // A key without this language's text; text that is no key (a name, a number, text already translated where it
  // was made and looked up again where it is drawn) only with BF_DEV_LANG_MISSING=all.
  static const bool all = [] {
    const char* v = std::getenv("BF_DEV_LANG_MISSING");
    return v && std::string_view(v) == "all";
  }();
  if (!out && (it != t.end() || all)) NoteMissing(english, l);
#endif
  return out;
}

constexpr const char* kCodes[kCount] = {"en", "fr", "de", "it", "es", "ja"};
constexpr const char* kOwn[kCount] = {"English", "Fran\xC3\xA7" "ais", "Deutsch", "Italiano", "Espa\xC3\xB1" "ol",
                                      "\xE6\x97\xA5\xE6\x9C\xAC\xE8\xAA\x9E"};
constexpr const char* kEnglishNames[kCount] = {"ENGLISH", "FRENCH", "GERMAN", "ITALIAN", "SPANISH", "JAPANESE"};
// user_language's values (XCONFIG_USER_LANGUAGE) in Lang's order.
constexpr int kGameValues[kCount] = {1, 4, 3, 6, 5, 2};

}  // namespace

Lang Current() { return Lang(g_current.load(std::memory_order_relaxed)); }

void SetCurrent(Lang l) {
  if (int(l) < 0 || int(l) >= kCount) l = Lang::kEnglish;
  if (g_current.exchange(int(l)) != int(l)) REXLOG_INFO("BF lang: our menus in {}", EnglishName(l));
}

Lang FromGameValue(int value) {
  for (int i = 0; i < kCount; ++i)
    if (kGameValues[i] == value) return Lang(i);
  return SystemLanguage();
}

int GameValue(Lang l) { return kGameValues[std::clamp(int(l), 0, kCount - 1)]; }

Lang FromCode(std::string_view code) {
  for (int i = 0; i < kCount; ++i)
    if (code.size() >= 2 && code.substr(0, 2) == kCodes[i]) return Lang(i);
  if (code.size() >= 2 && code.substr(0, 2) == "jp") return Lang::kJapanese;
  return Lang::kEnglish;
}

Lang SystemLanguage() {
#if defined(_WIN32)
  switch (PRIMARYLANGID(GetUserDefaultUILanguage())) {
    case LANG_FRENCH: return Lang::kFrench;
    case LANG_GERMAN: return Lang::kGerman;
    case LANG_ITALIAN: return Lang::kItalian;
    case LANG_SPANISH: return Lang::kSpanish;
    case LANG_JAPANESE: return Lang::kJapanese;
    default: return Lang::kEnglish;
  }
#else
  for (const char* var : {"LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"}) {
    const char* v = std::getenv(var);
    if (!v || !*v || std::strcmp(v, "C") == 0 || std::strcmp(v, "POSIX") == 0) continue;
    return FromCode(v);  // "de_DE.UTF-8" -> German; an unknown one is English
  }
  return Lang::kEnglish;
#endif
}

const char* Code(Lang l) { return kCodes[std::clamp(int(l), 0, kCount - 1)]; }
const char* OwnName(Lang l) { return kOwn[std::clamp(int(l), 0, kCount - 1)]; }
const char* EnglishName(Lang l) { return kEnglishNames[std::clamp(int(l), 0, kCount - 1)]; }

// "TEXT##context": the same English text as another key with another meaning (the server browser's TYPE column, the
// A button's TYPE), a key of its own; shown without the ##context part. Interned, so the pointer lives on.
static const char* WithoutContext(const char* key) {
  const char* mark = std::strstr(key, "##");
  if (!mark) return key;
  static std::mutex m;
  static std::unordered_map<std::string, std::string> shown;
  std::lock_guard lock(m);
  auto [it, added] = shown.try_emplace(key, std::string(key, size_t(mark - key)));
  return it->second.c_str();
}

const char* T(const char* english) {
  if (!english) return "";
  const char* t = Lookup(english);
  return t ? t : WithoutContext(english);
}

std::string T(const std::string& english) {
  const char* t = Lookup(english);
  if (t) return std::string(t);
  const size_t mark = english.find("##");
  return mark == std::string::npos ? english : english.substr(0, mark);
}

std::string Upper(std::string_view s) {
  std::string out;
  out.reserve(s.size() + 4);
  for (size_t i = 0; i < s.size(); ++i) {
    const unsigned char c = static_cast<unsigned char>(s[i]);
    if (c < 0x80) {
      out += (c >= 'a' && c <= 'z') ? char(c - 32) : char(c);
      continue;
    }
    if (c == 0xC3 && i + 1 < s.size()) {  // U+00C0..U+00FF
      const unsigned char n = static_cast<unsigned char>(s[i + 1]);
      ++i;
      if (n == 0x9F) {  // ß
        out += "SS";
      } else if (n == 0xBF) {  // ÿ -> Ÿ (U+0178)
        out += "\xC5\xB8";
      } else if (n >= 0xA0 && n <= 0xBE && n != 0xB7) {  // à..þ (not ÷) -> À..Þ
        out += char(0xC3), out += char(n - 0x20);
      } else {
        out += char(0xC3), out += char(n);
      }
      continue;
    }
    if (c == 0xC5 && i + 1 < s.size() && static_cast<unsigned char>(s[i + 1]) == 0x93) {  // œ -> Œ
      out += "\xC5\x92";
      ++i;
      continue;
    }
    out += char(c);
  }
  return out;
}

bool NeedsWideFont(std::string_view s) {
  for (size_t i = 0; i < s.size(); ++i) {
    const unsigned char c = static_cast<unsigned char>(s[i]);
    if (c >= 0xE3) return true;  // U+3000 and up (kana, kanji, full width forms)
  }
  return false;
}

}  // namespace bf1943::lang
