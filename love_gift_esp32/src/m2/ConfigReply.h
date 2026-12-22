#pragma once

#include <ArduinoJson.h>
#include <string.h>

#include "WifiFlow.h"

namespace gift {

constexpr size_t MaxReply = 1024;

// Keep lengths in UTF-8 bytes. Reject embedded NULs and truncation.
template<size_t N>
bool copyField(JsonVariantConst value, char (&dest)[N]) {
    if (!value.is<const char *>()) return false;
    const JsonString text = value.as<JsonString>();
    if (!text.size() || text.size() >= N || memchr(text.c_str(), 0, text.size())) return false;
    memcpy(dest, text.c_str(), text.size());
    dest[text.size()] = 0;
    return true;
}

inline bool parseReply(const char *body, size_t length, Network &dest) {
    if (!body || !length || length > MaxReply || memchr(body, 0, length)) return false;
    JsonDocument json;
    if (deserializeJson(json, body, length, DeserializationOption::NestingLimit(1))) return false;
    Network n;
    if (!json["id"].is<uint32_t>() || !copyField(json["ssid"], n.ssid) ||
        !copyField(json["password"], n.password)) return false;
    n.revision = json["id"].as<uint32_t>();
    if (!n.revision || !validNetwork(n)) return false;
    dest = n;
    return true;
}

}  // namespace gift
