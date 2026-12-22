#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "ConfigReply.h"

using namespace gift;

static Network profile(uint32_t id, const char *name) {
    Network n;
    n.revision = id;
    strcpy(n.ssid, name);
    memset(n.password, 'x', 12);  // synthetic fixture only
    return n;
}

static Network phone, oldHome, newHome;

struct Fake : Ports {
    uint32_t clock = 0, latency = 0;
    Network selected, stored, offer;
    bool link = false, server = true, writable = true, guide = false, acceptReports = true;
    int attempts = 0, fetches = 0, writes = 0, reports = 0;
    Result last = Result::None;
    uint32_t lastId = 0;
    uint32_t now() override { return clock; }
    void join(const Network &n) override { selected = n; link = false; ++attempts; }
    bool online(const Network &n) override {
        return link && selected.revision == n.revision && !strcmp(selected.ssid, n.ssid);
    }
    bool fetch(Network &n) override {
        ++fetches;
        n = offer;
        return server && n.revision;
    }
    bool report(uint32_t id, Result result) override {
        ++reports;
        last = result;
        lastId = id;
        clock += latency;
        return server && acceptReports;
    }
    bool save(const Network &n) override {
        ++writes;
        if (writable) stored = n;
        return writable;
    }
    void changed(State, bool showGuide) override { guide = showGuide; }
};

struct Run {
    Fake io;
    WifiFlow flow{io};

    void boot(Network saved = Network{}) {
        io.stored = saved;
        flow.start(phone, io.stored);
    }
    void step(uint32_t elapsed = 0) { io.clock += elapsed; flow.tick(); }
    void connected() { io.link = true; step(); }
    void startTrial() {
        assert(flow.state() == State::Hotspot);
        connected();
        assert(flow.state() == State::Waiting);
        io.offer = newHome;
        step();
        assert(flow.state() == State::Trial && io.guide && io.writes == 0);
    }
};

static void firstUse() {
    Run r;
    r.boot();
    assert(r.io.guide && r.flow.state() == State::Hotspot);
    r.step(15000);
    assert(r.io.attempts == 2 && !r.io.fetches);
    r.startTrial();
    r.connected();
    assert(r.io.last == Result::Verifying && r.io.stored.revision == 2);
    assert(r.flow.state() == State::Online && !r.io.guide);
    r.io.server = false;
    r.step();
    assert(r.io.last == Result::Connected && r.io.lastId == 2);
    const int attempts = r.io.attempts;
    r.step(200000);
    assert(r.flow.state() == State::Online && r.io.attempts == attempts);
    r.io.server = true;
    r.step(5000);
    const int reports = r.io.reports;
    r.step(60000);
    assert(r.io.reports == reports && r.io.fetches == 1 && r.io.writes == 1);
}

static void outage() {
    Run r;
    r.io.clock = UINT32_MAX - 20000;
    r.boot(oldHome);
    r.connected();
    r.io.link = false;
    r.step();
    r.step(15000);
    assert(!r.io.guide && r.io.selected.revision == 1);
    r.connected();
    r.io.link = false;
    r.step();
    r.step(179999);
    assert(!r.io.guide);
    r.step(1);
    assert(r.io.guide && r.flow.state() == State::Hotspot);
    r.step(15000);
    assert(r.io.guide && r.flow.state() == State::Home);
    r.step(15000);
    r.connected();
    r.step(60000);
    assert(r.flow.state() == State::Home);
    r.connected();
    assert(!r.io.guide && r.flow.state() == State::Online && r.io.writes == 0);
}

static void retry() {
    Run r;
    r.boot(oldHome);
    r.step(180000);
    r.startTrial();
    r.step(30000);
    assert(r.io.stored.revision == 1 && !r.io.writes && r.flow.state() == State::Hotspot);
    r.connected();
    r.step();
    assert(r.io.last == Result::JoinTimeout && r.io.lastId == 2);
    assert(r.flow.state() == State::Waiting);
    int fetches = r.io.fetches;
    r.step(4999);
    assert(r.io.fetches == fetches);
    r.step(1);
    assert(r.io.fetches == fetches + 1 && r.flow.state() == State::Waiting);
    r.io.offer.revision = 3;
    r.step(5000);
    r.connected();
    assert(r.io.stored.revision == 3 && r.flow.state() == State::Online);
}

static void failures() {
    for (int scenario = 0; scenario < 4; ++scenario) {
        Run r;
        r.boot(oldHome);
        r.step(180000);
        r.startTrial();
        if (scenario == 0) {
            r.boot(r.io.stored);  // reset while candidate is in RAM
            assert(r.io.selected.revision == 1 && !r.io.guide);
            continue;
        }
        r.io.server = scenario != 1;
        r.io.writable = scenario != 2;
        if (scenario == 3) r.io.latency = 31000;
        r.connected();
        if (scenario != 2) r.step(30000);
        assert(r.io.stored.revision == 1 && r.flow.state() == State::Hotspot);
        r.io.server = true;
        r.io.latency = 0;
        r.connected();
        r.step();
        assert(r.io.last == (scenario == 2 ? Result::StorageError : Result::ServiceTimeout));
        assert(r.flow.state() == State::Waiting);
    }
}

static void parse() {
    Network n;
    auto accepts = [&](const char *s) { return parseReply(s, strlen(s), n); };
    assert(accepts(R"({"id":1,"ssid":"lab","password":"xxxxxxxx"})"));
    assert(n.revision == 1 && !strcmp(n.ssid, "lab"));
    assert(!accepts(R"({"id":0,"ssid":"lab","password":"xxxxxxxx"})"));
    assert(!accepts(R"({"id":-3,"ssid":"lab","password":"xxxxxxxx"})"));
    assert(!accepts(R"({"id":2,"ssid":"lab","password":"short"})"));
    assert(!accepts(R"({"id":2,"ssid":"lab\u0000tail","password":"xxxxxxxx"})"));
    assert(!accepts(R"({"id":2,"ssid":"123456789012345678901234567890123","password":"xxxxxxxx"})"));
    assert(!accepts(R"({"id":2,"ssid":"lab","password":12345678})"));
    assert(!accepts("{"));
    assert(!parseReply("{}", MaxReply + 1, n));
    assert(n.revision == 1);
}

static void staleReportAndRecovery() {
    Run r;
    r.boot(oldHome);
    r.connected();
    r.io.acceptReports = false;
    r.step();
    r.io.link = false;
    r.step();
    r.step(180000);
    r.connected();
    r.io.offer = oldHome;
    const int before = r.io.reports;
    r.step();
    assert(r.io.reports == before);  // never claim home success via phone
    assert(r.flow.state() == State::Waiting);  // old id
    r.io.offer = profile(2, phone.ssid);
    r.step(5000);
    assert(r.flow.state() == State::Waiting);  // hotspot is never a home profile
    r.io.offer = newHome;
    r.step(5000);
    assert(r.flow.state() == State::Trial);
    r.io.acceptReports = true;
    r.connected();
    assert(r.io.stored.revision == 2 && !r.io.guide);
}

static void failedAckDoesNotBlockNewId() {
    Run r;
    r.boot();
    r.startTrial();
    r.step(30000);
    r.connected();
    r.io.acceptReports = false;
    r.io.offer.revision = 4;
    r.step();
    assert(r.io.last == Result::JoinTimeout && r.flow.state() == State::Trial);
    r.io.acceptReports = true;
    r.connected();
    assert(r.io.stored.revision == 4);
}

int main() {
    phone = profile(0, "lab-phone");
    oldHome = profile(1, "lab-old");
    newHome = profile(2, "lab-new");
    parse();
    firstUse();
    outage();
    retry();
    failures();
    staleReportAndRecovery();
    failedAckDoesNotBlockNewId();
    puts("Wi-Fi flow and reply tests passed");
    return 0;
}
