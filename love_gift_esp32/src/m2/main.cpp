#include <Arduino.h>
#include <HTTPClient.h>
#include <Preferences.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <time.h>

#include "ConfigReply.h"

#if __has_include("GiftConfig.local.h")
#include "GiftConfig.local.h"
#else
#include "GiftConfig.example.h"
#endif

namespace {
using namespace gift;

bool configured = false;

bool loadSettings(Network &phone) {
    const String host(origin);
    if (!host.startsWith("https://") || host.length() <= 8 ||
        host.substring(8).indexOf('/') >= 0 || host.indexOf('@') >= 0 ||
        host.indexOf('?') >= 0 || host.indexOf('#') >= 0 ||
        !*deviceToken || strpbrk(deviceToken, "\r\n ") ||
        !strstr(rootCA, "-----BEGIN CERTIFICATE-----") ||
        strlen(hotspotName) >= sizeof phone.ssid ||
        strlen(hotspotPassword) >= sizeof phone.password) return false;
    strcpy(phone.ssid, hotspotName);
    strcpy(phone.password, hotspotPassword);
    return validNetwork(phone);
}

Network readHome() {
    Network n;
    Preferences prefs;
    if (!prefs.begin("gift-wifi", true)) return n;
    if (prefs.getBytesLength("home-v1") == sizeof n &&
        prefs.getBytes("home-v1", &n, sizeof n) != sizeof n) n = Network{};
    prefs.end();
    return n;
}

bool readConfig(HTTPClient &http, Network &candidate) {
    const int length = http.getSize();
    WiFiClient *stream = http.getStreamPtr();
    if (!stream || length <= 0 || length > int(MaxReply)) return false;
    char body[MaxReply];
    int received = 0;
    const uint32_t start = millis();
    while (received < length && millis() - start < 4000) {
        const int ready = stream->available();
        if (ready <= 0) {
            if (!stream->connected()) return false;
            delay(5);
            continue;
        }
        const int count = ready < length - received ? ready : length - received;
        const int bytes = stream->read(reinterpret_cast<uint8_t *>(body + received), count);
        if (bytes <= 0) return false;
        received += bytes;
    }
    return received == length && parseReply(body, received, candidate);
}

// A phone hotspot may appear minutes after boot. Start SNTP only with an IP,
// and restart it if a previous network could not reach a time server.
bool clockReady() {
    if (time(nullptr) >= 1704067200) return true;
    static bool started = false;
    static uint32_t lastAttempt = 0;
    if (!started || millis() - lastAttempt >= 30000) {
        configTime(0, 0, "ntp.aliyun.com", "pool.ntp.org");
        started = true;
        lastAttempt = millis();
    }
    return false;
}

// Only contact the configured HTTPS origin. Refuse requests before SNTP sync.
bool request(Network *candidate, const char *payload) {
    if (WiFi.status() != WL_CONNECTED || !clockReady()) return false;
    WiFiClientSecure tls;
    tls.setCACert(rootCA);
    tls.setHandshakeTimeout(5);
    HTTPClient http;
    http.setConnectTimeout(4000);
    http.setTimeout(4000);
    http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);
    http.useHTTP10(true);
    const String url = String(origin) + (candidate ? "/api/wifi/config" : "/api/wifi/status");
    if (!http.begin(tls, url)) return false;
    http.addHeader("Authorization", String("Bearer ") + deviceToken);
    http.addHeader("Cache-Control", "no-store");
    bool ok;
    if (candidate) {
        ok = http.GET() == HTTP_CODE_OK && readConfig(http, *candidate);
    } else {
        http.addHeader("Content-Type", "application/json");
        const int code = http.POST(String(payload));
        ok = code == HTTP_CODE_OK || code == HTTP_CODE_NO_CONTENT;
    }
    http.end();
    return ok;
}

class EspPorts final : public Ports {
public:
    uint32_t now() override { return millis(); }

    void join(const Network &network) override {
        WiFi.disconnect(false, false);
        WiFi.begin(network.ssid, network.password);
    }

    bool online(const Network &network) override {
        return WiFi.status() == WL_CONNECTED && WiFi.localIP() != IPAddress(0, 0, 0, 0)
            && WiFi.SSID() == network.ssid;
    }

    bool fetch(Network &candidate) override {
        return request(&candidate, nullptr);
    }

    bool report(uint32_t id, Result result) override {
        const char *status = "failed";
        const char *reason = "";
        switch (result) {
        case Result::Verifying: status = "verifying"; break;
        case Result::Connected: status = "connected"; break;
        case Result::JoinTimeout: reason = "join_timeout"; break;
        case Result::ServiceTimeout: reason = "service_timeout"; break;
        case Result::StorageError: reason = "storage_error"; break;
        default: return false;
        }
        char body[108];
        snprintf(body, sizeof body,
                 R"({"id":%lu,"status":"%s","reason":"%s"})",
                 (unsigned long)id, status, reason);
        return request(nullptr, body);
    }

    bool save(const Network &network) override {
        // One NVS blob: never commit an SSID separately from its password.
        Preferences prefs;
        if (!prefs.begin("gift-wifi", false)) return false;
        const bool ok = prefs.putBytes("home-v1", &network, sizeof network) == sizeof network;
        prefs.end();
        return ok;
    }

    void changed(State state, bool showGuide) override {
        // Screen integration consumes the latest desired page, not every retry.
        static const char *const names[] = {"home", "online", "hotspot", "waiting", "trial"};
        Serial.printf("wifi=%s guide=%d\n", names[static_cast<unsigned>(state)], showGuide);
    }
};

EspPorts ports;
WifiFlow flow(ports);
}  // namespace

void setup() {
    Serial.begin(115200);
    gift::Network phone;
    if (!loadSettings(phone)) {
        Serial.println("Wi-Fi disabled: configure include/GiftConfig.local.h");
        return;
    }
    // Disable SDK flash writes before STA starts. Only save() owns the verified profile.
    WiFi.persistent(false);
    WiFi.setAutoReconnect(false);
    if (!WiFi.mode(WIFI_STA)) {
        Serial.println("Wi-Fi STA initialization failed");
        return;
    }
    flow.start(phone, readHome());
    configured = true;
}

void loop() {
    if (configured) flow.tick();
    delay(50);
}
