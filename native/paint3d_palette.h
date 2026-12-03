//paint3d palette database
#pragma once

#include <algorithm>
#include <array>
#include <cctype>
#include <cstdint>
#include <cstdio>
#include <sstream>
#include <string>
#include <vector>

namespace app {
namespace tools {

struct Paint3DSet {
  std::string name;
  std::array<uint32_t, 3> shades{{0, 0, 0}};
  std::array<std::vector<uint32_t>, 3> aliases;
};

class Paint3DPaletteDatabase {
public:
  std::vector<Paint3DSet> sets;

  static Paint3DPaletteDatabase defaults() {
    Paint3DPaletteDatabase db;
    Paint3DSet gray;
    gray.name = "Gray Metal";
    gray.shades = {{0x494D67u, 0x75758Au, 0xA6A6A8u}};
    Paint3DSet red;
    red.name = "Red Armor";
    red.shades = {{0x780F21u, 0xB42222u, 0xD56650u}};
    db.sets.push_back(gray);
    db.sets.push_back(red);
    return db;
  }

  // A strict six-digit RGB parser to avoid accidental color matches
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

  static Paint3DPaletteDatabase fromString(const std::string& data) {
    Paint3DPaletteDatabase db;
    for (const auto& line : split(data, ';')) {
      if (line.empty()) continue;
      auto fields = split(line, '|');
      if (fields.size() != 4 && fields.size() != 7)
        continue;
      Paint3DSet set;
      set.name = trim(fields[0]);
      if (set.name.empty())
        continue;
      bool ok = true;
      for (int i = 0; i < 3; ++i)
        ok = parseHex(trim(fields[i+1]), set.shades[i]) && ok;
      if (fields.size() == 7)
        for (int i = 0; i < 3; ++i)
          ok = parseAliases(fields[4+i], set.aliases[i]) && ok;
      if (ok)
        db.sets.push_back(set);
    }
    return db.sets.empty() ? defaults() : db;
  }

  std::string serialize() const {
    std::string result;
    for (const auto& set : sets) {
      if (!result.empty()) result += ';';
      std::string name = set.name;
      for (auto& c : name) if (c == ';' || c == '|') c = ' ';
      result += name;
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

  // Returns 0 shadow, 1 midtone, 2 highlight, or 1 for unregistered colors
  int toneFor(uint32_t rgb) const {
    rgb &= 0xFFFFFFu;
    for (const auto& set : sets) {
      for (int tone = 0; tone < 3; ++tone) {
        if (set.shades[tone] == rgb)
          return tone;
        for (uint32_t alias : set.aliases[tone])
          if (alias == rgb)
            return tone;
      }
    }
    return 1;
  }

  uint32_t midtone(int targetSet) const {
    if (sets.empty()) return 0;
    if (targetSet < 0 || targetSet >= (int)sets.size())
      targetSet = 0;
    return sets[targetSet].shades[1];
  }

  uint32_t remap(uint32_t rgb, int targetSet) const {
    if (sets.empty()) return rgb & 0xFFFFFFu;
    if (targetSet < 0 || targetSet >= (int)sets.size())
      targetSet = 0;
    return sets[targetSet].shades[toneFor(rgb)];
  }
};

} // namespace tools
} // namespace app
