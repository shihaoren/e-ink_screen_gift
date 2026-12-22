#pragma once

// Copy to GiftConfig.local.h (ignored by Git). Empty values disable provisioning.
// Only the phone hotspot credentials may be shown on the e-paper.
namespace gift {
constexpr char hotspotName[] = "";
constexpr char hotspotPassword[] = "";
constexpr char origin[] = "";  // https://host[:port] without path or trailing slash
constexpr char deviceToken[] = "";  // independent per-device bearer token
constexpr char rootCA[] = R"PEM()PEM";  // full PEM root CA for the server
}
