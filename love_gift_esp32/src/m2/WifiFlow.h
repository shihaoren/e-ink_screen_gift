#pragma once

#include <stdint.h>

namespace gift {

// Global monotonic server revision, zero denotes an unconfigured device.
struct Network {
    uint32_t revision = 0;
    char ssid[33] = {};
    char password[64] = {};
};

bool validNetwork(const Network &network);

enum class State { Home, Online, Hotspot, Waiting, Trial };
enum class Result { None, Verifying, Connected, JoinTimeout, ServiceTimeout, StorageError };

struct Ports {
    virtual uint32_t now() = 0;
    virtual void join(const Network &network) = 0;
    virtual bool online(const Network &network) = 0;
    virtual bool fetch(Network &candidate) = 0;
    virtual bool report(uint32_t revision, Result result) = 0;
    virtual bool save(const Network &network) = 0;
    virtual void changed(State state, bool showGuide) = 0;
};

class WifiFlow {
public:
    explicit WifiFlow(Ports &ports) : io(ports) {}
    void start(const Network &hotspot, const Network &stored);
    void tick();
    State state() const { return current; }
    bool showGuide() const { return guiding; }

private:
    Ports &io;
    Network home, hotspot, trial;
    State current = State::Home;
    bool guiding = false;
    bool triedService = false;
    Result pending = Result::None;
    uint32_t pendingId = 0;
    uint32_t highestId = 0;
    uint32_t entered = 0;
    uint32_t offlineSince = 0;
    uint32_t lastPoll = 0;

    void enter(State state);
    void fallback();
    void finish(Result result);
    void poll();
    void checkTrial();
};

}  // namespace gift
