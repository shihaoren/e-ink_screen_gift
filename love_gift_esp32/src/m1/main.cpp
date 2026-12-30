#include <Arduino.h>

#include "utility/EPD_5in65f.h"

namespace {
constexpr int PortraitWidth = frame565::Height;
constexpr int PortraitHeight = frame565::Width;

bool colorsShown = false;
bool failed = false;
unsigned successfulRefreshes = 0;

// Clockwise from the top left: one black, two red, three blue, four green bars.
uint8_t portraitPixel(int x, int y) {
    if (x == 0 || x == PortraitWidth - 1 || y == 0 || y == PortraitHeight - 1)
        return EPD_5IN65F_BLACK;

    const int distanceFromCenter = abs(x - PortraitWidth / 2);
    if ((y >= 180 && y < 260 && abs(distanceFromCenter - (y - 180)) <= 3) ||
        (y >= 180 && y < 380 && distanceFromCenter <= 3))
        return EPD_5IN65F_BLACK;

    if (y >= 20 && y < 68) {
        if (x >= 20 && x < 26) return EPD_5IN65F_BLACK;
        if (x >= 412 && x < 428 && (x - 412) % 10 < 6) return EPD_5IN65F_RED;
    }
    if (y >= 532 && y < 580) {
        if (x >= 402 && x < 428 && (x - 402) % 10 < 6) return EPD_5IN65F_BLUE;
        if (x >= 20 && x < 56 && (x - 20) % 10 < 6) return EPD_5IN65F_GREEN;
    }
    return EPD_5IN65F_WHITE;
}

uint8_t colorsPixel(int x, int) {
    return x * 7 / frame565::Width;
}

uint8_t portrait90Pixel(int x, int y) {
    // The same counterclockwise rotation as the backend's current 5.65 F profile.
    return portraitPixel(PortraitWidth - 1 - y, x);
}

using Pixel = uint8_t (*)(int, int);

template <Pixel pixel>
size_t packedRow(void *, size_t y, uint8_t *dest) {
    for (int i = 0; i < static_cast<int>(frame565::RowBytes); ++i)
        dest[i] = (pixel(2 * i, y) << 4) | pixel(2 * i + 1, y);
    return frame565::RowBytes;
}

const frame565::Source Colors{frame565::FrameBytes, nullptr, packedRow<colorsPixel>};
const frame565::Source Portrait{frame565::FrameBytes, nullptr, packedRow<portrait90Pixel>};
// CRC32 of the fixed input frames, before any optional 180-degree flip.
constexpr uint32_t ColorsCrc = 0x9685DD1Du;
constexpr uint32_t PortraitCrc = 0x4D801FAAu;

void status() {
    Serial.printf("M1 5.65F ready=%d stopped=%d refreshes=%u | c=colors p=portrait90 "
                  "r=portrait270 ?=status\n",
                  !failed && displayReady565(), failed, successfulRefreshes);
}

void command(char key) {
    if (key == '?') {
        status();
        return;
    }
    if (key != 'c' && key != 'p' && key != 'r') return;
    if (failed) {
        Serial.println("STOP: inspect the panel and power before restarting");
        return;
    }
    if (key != 'c' && !colorsShown) {
        Serial.println("Run c successfully before a portrait test");
        return;
    }
    if (!displayReady565()) {
        Serial.println("WAIT: 180 s from boot or the previous refresh end; request discarded");
        return;
    }

    const bool colors = key == 'c';
    const bool flip = key == 'r';
    DEV_Module_Init();
    Serial.printf("M1 refresh %u pattern=%s\n", successfulRefreshes + 1,
                  colors ? "colors" : (flip ? "portrait270" : "portrait90"));
    if (!display565(colors ? Colors : Portrait, flip, colors ? ColorsCrc : PortraitCrc)) {
        failed = true;
        Serial.println("M1 failed; further refresh commands are locked for this boot");
        return;
    }
    colorsShown = colorsShown || colors;
    ++successfulRefreshes;
}
}  // namespace

void setup() {
    Serial.begin(115200);
    status();
}

void loop() {
    while (Serial.available() > 0)
        command(static_cast<char>(Serial.read()));
    delay(10);
}
