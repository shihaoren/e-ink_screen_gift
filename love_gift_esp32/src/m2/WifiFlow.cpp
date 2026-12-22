#include "WifiFlow.h"

#include <string.h>

namespace gift {
namespace {
constexpr uint32_t RecoveryMs = 180000;
constexpr uint32_t JoinMs = 15000;
constexpr uint32_t PollMs = 5000;
constexpr uint32_t TrialMs = 30000;
constexpr uint32_t CheckOldMs = 60000;
}

bool validNetwork(const Network &n) {
    const char *end = static_cast<const char *>(memchr(n.password, 0, sizeof n.password));
    return n.ssid[0] && memchr(n.ssid, 0, sizeof n.ssid) && end && end - n.password >= 8;
}

void WifiFlow::start(const Network &phone, const Network &stored) {
    hotspot = phone;
    home = stored.revision && validNetwork(stored) ? stored : Network{};
    trial = Network{};
    highestId = pendingId = home.revision;
    // A reset may have interrupted the final acknowledgement. Reports are idempotent.
    pending = home.revision ? Result::Connected : Result::None;
    offlineSince = io.now();
    guiding = !home.revision;
    enter(guiding ? State::Hotspot : State::Home);
}

void WifiFlow::enter(State next) {
    current = next;
    entered = io.now();
    lastPoll = entered - PollMs;
    if (next == State::Online) guiding = false;
    if (next == State::Hotspot) guiding = true;
    io.changed(next, guiding);
    if (next == State::Home) io.join(home);
    if (next == State::Hotspot) io.join(hotspot);
    if (next == State::Trial) io.join(trial);
}

void WifiFlow::fallback() {
    enter(home.revision ? State::Home : State::Hotspot);
}

void WifiFlow::finish(Result result) {
    pending = result;
    pendingId = trial.revision;
    if (result == Result::Connected) home = trial;
    trial = Network{};
    enter(result == Result::Connected ? State::Online : State::Hotspot);
}

void WifiFlow::checkTrial() {
    if (io.now() - entered >= TrialMs) {
        finish(triedService ? Result::ServiceTimeout : Result::JoinTimeout);
        return;
    }
    if (!io.online(trial) || io.now() - lastPoll < PollMs) return;
    triedService = true;
    const bool verified = io.report(trial.revision, Result::Verifying);
    lastPoll = io.now();
    // HTTPS can block. Check the deadline and network again before committing.
    if (!verified || lastPoll - entered >= TrialMs || !io.online(trial)) return;
    finish(io.save(trial) ? Result::Connected : Result::StorageError);
}

void WifiFlow::poll() {
    if (io.now() - lastPoll < PollMs) return;
    // Never confirm a home connection over the phone hotspot after a reboot.
    if (pending != Result::None && (pending != Result::Connected || current == State::Online)) {
        if (io.report(pendingId, pending)) pending = Result::None;
        lastPoll = io.now();
        // A stale acknowledgement must not lock the owner out of provisioning.
        if (current == State::Online) return;
    }
    if (current != State::Waiting) return;
    Network candidate;
    const bool received = io.fetch(candidate);
    lastPoll = io.now();
    if (!received || !validNetwork(candidate) || candidate.revision <= highestId ||
        strcmp(candidate.ssid, hotspot.ssid) == 0) return;
    pending = Result::None;
    highestId = candidate.revision;
    trial = candidate;
    triedService = false;
    enter(State::Trial);
}

void WifiFlow::tick() {
    // Unsigned differences stay valid across the millis() rollover.
    const uint32_t now = io.now();
    switch (current) {
    case State::Home:
        if (io.online(home)) enter(State::Online);
        else if (!guiding && now - offlineSince >= RecoveryMs) enter(State::Hotspot);
        else if (now - entered >= JoinMs) enter(guiding ? State::Hotspot : State::Home);
        break;
    case State::Online:
        if (!io.online(home)) {
            offlineSince = now;
            enter(State::Home);
        } else if (pending != Result::None) {
            poll();
        }
        break;
    case State::Hotspot:
        if (io.online(hotspot)) enter(State::Waiting);
        else if (now - entered >= JoinMs) fallback();
        break;
    case State::Waiting:
        if (!io.online(hotspot) || (home.revision && now - entered >= CheckOldMs)) fallback();
        else poll();
        break;
    case State::Trial:
        checkTrial();
        break;
    }
}

}  // namespace gift
