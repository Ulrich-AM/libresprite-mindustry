//paint3d palette database with variable tone counts
#pragma once

#include <algorithm>
#include <cmath>
#include <cctype>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

namespace app {
namespace tools {

struct Paint3DSet {
  std::string name;
  std::vector<uint32_t> shades;
  std::vector<std::vector<uint32_t>> aliases;
};

class Paint3DPaletteDatabase {
public:
  static constexpr int kMinShades = 3;
  static constexpr int kMaxShades = 8;

  std::vector<Paint3DSet> sets;

  static Paint3DPaletteDatabase defaults() {
    Paint3DPaletteDatabase db;
    Paint3DSet gray;
    gray.name = "Gray Metal";
    gray.shades = {0x494D67u, 0x75758Au, 0xA6A6A8u};
    gray.aliases.resize(3);
    Paint3DSet red;
    red.name = "Red Armor";
    red.shades = {0x780F21u, 0xB42222u, 0xD56650u};
    red.aliases.resize(3);
    db.sets.push_back(gray);
    db.sets.push_back(red);
    return db;
  }

  static bool parseHex(const std::string& input, uint32_t& out) {
    const std::string text = input.size() == 7 && input[0] == '#' ?
                             input.substr(1) : input;
    if (text.size() != 6)
      return false;
    uint32_t result = 0;
    for (char c : text) {
      unsigned digit;
      if (c >= '0' && c <= '9') digit = c-'0';
      else if (c >= 'a' && c <= 'f') digit = c-'a'+10;
      else if (c >= 'A' && c <= 'F') digit = c-'A'+10;
      else return false;
      result = (result << 4) | digit;
    }
    out = result;
    return true;
  }

  static std::string hex(uint32_t rgb) {
    char str[8];
    std::snprintf(str, sizeof(str), "#%06X", (unsigned)(rgb & 0xFFFFFFu));
    return str;
  }

  static std::vector<std::string> split(const std::string& s, char sep) {
    std::vector<std::string> parts;
    std::size_t begin = 0;
    while (true) {
      auto end = s.find(sep, begin);
      parts.push_back(s.substr(begin, end == std::string::npos ? end : end-begin));
      if (end == std::string::npos)
        break;
      begin = end+1;
    }
    return parts;
  }

  static std::string trim(std::string value) {
    auto notSpace = [](unsigned char c) { return !std::isspace(c); };
    value.erase(value.begin(),
                std::find_if(value.begin(), value.end(), notSpace));
    value.erase(std::find_if(value.rbegin(), value.rend(), notSpace).base(),
                value.end());
    return value;
  }

  static bool parseAliases(const std::string& text, std::vector<uint32_t>& result) {
    result.clear();
    if (trim(text).empty())
      return true;
    for (const auto& piece : split(text, ',')) {
      uint32_t rgb;
      if (!parseHex(trim(piece), rgb))
        return false;
      result.push_back(rgb);
    }
    return true;
  }

  static std::string aliasText(const std::vector<uint32_t>& aliases) {
    std::string result;
    for (auto color : aliases) {
      if (!result.empty()) result += ", ";
      result += hex(color);
    }
    return result;
  }

  // A shade's position is proportional to its distance along the tone ramp.
  // This lets a three-shade material be painted over a six-shade material.
  static int mapTone(int index, int fromCount, int toCount) {
    if (fromCount <= 1 || toCount <= 1)
      return 0;
    return (index*(toCount-1)*2 + fromCount-1)/(2*(fromCount-1));
  }

  // Resample a set when a user switches from three shades to six (or back).
  // The former shades remain usable as aliases at their closest new slots.
  static Paint3DSet resizeSet(const Paint3DSet& original, int count) {
    if (original.shades.size() < kMinShades ||
        count < kMinShades || count > kMaxShades)
      return original;

    const int oldCount = (int)original.shades.size();
    if (oldCount == count)
      return original;

    Paint3DSet target;
    target.name = original.name;
    target.shades.resize(count);
    target.aliases.resize(count);
    for (int i = 0; i < count; ++i) {
      const double position =
        double(i)*(oldCount-1)/double(count-1);
      const int lo = (int)position;
      const int hi = std::min(oldCount-1, lo+1);
      const double fraction = position-lo;
      const uint32_t first = original.shades[lo];
      const uint32_t second = original.shades[hi];
      uint32_t color = 0u;
      for (int shift : {16, 8, 0}) {
        const int a = (first >> shift)&255;
        const int b = (second >> shift)&255;
        const uint32_t channel =
          (uint32_t)std::lround(double(a)*(1.0-fraction)+double(b)*fraction);
        color |= channel << shift;
      }
      target.shades[i] = color;
    }
    for (int i = 0; i < oldCount; ++i) {
      const int targetTone = mapTone(i, oldCount, count);
      auto& aliases = target.aliases[targetTone];
      const uint32_t oldShade = original.shades[i];
      if (oldShade != target.shades[targetTone])
        aliases.push_back(oldShade);
      if (i < (int)original.aliases.size())
        for (uint32_t alias : original.aliases[i])
          if (alias != target.shades[targetTone] &&
              std::find(aliases.begin(), aliases.end(), alias) == aliases.end())
            aliases.push_back(alias);
    }
    return target;
  }

  static Paint3DPaletteDatabase fromString(const std::string& data) {
    Paint3DPaletteDatabase db;
    for (const auto& line : split(data, ';')) {
      if (line.empty())
        continue;
      auto fields = split(line, '|');
      Paint3DSet set;
      if (fields.empty() || (set.name = trim(fields[0])).empty())
        continue;

      // Old versions saved name|shade*3, optionally followed by aliases*3.
      // New versions save name|v2|count|shade*count|aliases*count.
      int count = 3;
      int start = 1;
      bool hasAliases = false;
      if (fields.size() >= 3 && fields[1] == "v2") {
        if (fields[2].size() != 1 ||
            fields[2][0] < '0'+kMinShades ||
            fields[2][0] > '0'+kMaxShades)
          continue;
        count = fields[2][0]-'0';
        start = 3;
        hasAliases = true;
        if ((int)fields.size() != start+2*count)
          continue;
      }
      else if (fields.size() == 4 || fields.size() == 7) {
        hasAliases = fields.size() == 7;
      }
      else {
        continue;
      }

      set.shades.resize(count);
      set.aliases.resize(count);
      bool ok = true;
      for (int i = 0; i < count; ++i) {
        if (!parseHex(trim(fields[start+i]), set.shades[i]))
          ok = false;
        if (hasAliases &&
            !parseAliases(fields[start+count+i], set.aliases[i]))
          ok = false;
      }
      if (ok)
        db.sets.push_back(set);
    }
    return db.sets.empty() ? defaults() : db;
  }

  std::string serialize() const {
    std::string result;
    for (const auto& set : sets) {
      const int n = (int)set.shades.size();
      if (n < kMinShades || n > kMaxShades ||
          (int)set.aliases.size() != n)
        continue;
      if (!result.empty()) result += ';';
      std::string name = set.name;
      for (auto& c : name)
        if (c == ';' || c == '|') c = ' ';
      result += name + "|v2|" + std::to_string(n);
      for (uint32_t shade : set.shades)
        result += "|" + hex(shade);
      for (const auto& aliases : set.aliases) {
        result += "|";
        for (std::size_t i = 0; i < aliases.size(); ++i) {
          if (i) result += ",";
          result += hex(aliases[i]);
        }
      }
    }
    return result;
  }

  // Returns the source tone's exact position, or -1 for unknown colors.
  // Registered tone aliases are considered equivalent to their parent slot.
  bool locateTone(uint32_t rgb, int& count, int& index) const {
    rgb &= 0xFFFFFFu;
    for (const auto& set : sets) {
      const int n = (int)set.shades.size();
      for (int tone = 0; tone < n; ++tone) {
        if (set.shades[tone] == rgb ||
            (tone < (int)set.aliases.size() &&
             std::find(set.aliases[tone].begin(), set.aliases[tone].end(), rgb)
               != set.aliases[tone].end())) {
          count = n;
          index = tone;
          return true;
        }
      }
    }
    return false;
  }

  // The first central shade is used for unknown pixels, slot 3 of 6.
  uint32_t midtone(int targetSet) const {
    if (sets.empty()) return 0;
    if (targetSet < 0 || targetSet >= (int)sets.size())
      targetSet = 0;
    const auto& shades = sets[targetSet].shades;
    return shades[(shades.size()-1)/2];
  }

  uint32_t remap(uint32_t rgb, int targetSet) const {
    if (sets.empty())
      return rgb & 0xFFFFFFu;
    if (targetSet < 0 || targetSet >= (int)sets.size())
      targetSet = 0;
    const auto& target = sets[targetSet].shades;
    int sourceCount = 0;
    int sourceIndex = 0;
    if (!locateTone(rgb, sourceCount, sourceIndex))
      return midtone(targetSet);
    return target[mapTone(sourceIndex, sourceCount, (int)target.size())];
  }
};

} // namespace tools
} // namespace app
