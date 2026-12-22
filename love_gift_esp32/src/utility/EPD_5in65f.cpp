/*****************************************************************************
* | File      	:   EPD_5in65f.c
* | Author      :   Waveshare team
* | Function    :   5.65inch e-paper
* | Info        :
*----------------
* |	This version:   V1.0
* | Date        :   2020-07-23
* | Info        :
* -----------------------------------------------------------------------------
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documnetation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to  whom the Software is
# furished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS OR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
# THE SOFTWARE.
#
******************************************************************************/
#include "EPD_5in65f.h"
#include <Preferences.h>

static_assert(EPD_5IN65F_WIDTH == frame565::Width && EPD_5IN65F_HEIGHT == frame565::Height,
              "Wrong panel");
static uint32_t lastAttemptEnd = 0;
static bool stopped = false;

bool displayReady565() {
    // With no trustworthy wall clock after a reset, always wait a full interval.
    return !stopped && millis() - lastAttemptEnd >= 180000UL;
}

bool savedFlip565() {
    Preferences prefs;
    if (!prefs.begin("ink565", true)) return false;
    const bool flip = prefs.getBool("flip", false);
    prefs.end();
    return flip;
}

bool saveFlip565(bool flip) {
    Preferences prefs;
    if (!prefs.begin("ink565", false)) return false;
    const bool ok = prefs.putBool("flip", flip) == 1;
    prefs.end();
    return ok;
}

/******************************************************************************
function :	Software reset
parameter:
******************************************************************************/
static void EPD_5IN65F_Reset(void)
{
    DEV_Digital_Write(EPD_RST_PIN, 1);
    DEV_Delay_ms(200);
    DEV_Digital_Write(EPD_RST_PIN, 0);
    DEV_Delay_ms(1);
    DEV_Digital_Write(EPD_RST_PIN, 1);
    DEV_Delay_ms(200);
}

/******************************************************************************
function :	send command
parameter:
     Reg : Command register
******************************************************************************/
static void EPD_5IN65F_SendCommand(UBYTE Reg)
{
    DEV_Digital_Write(EPD_DC_PIN, 0);
    DEV_Digital_Write(EPD_CS_PIN, 0);
    DEV_SPI_WriteByte(Reg);
    DEV_Digital_Write(EPD_CS_PIN, 1);
}

/******************************************************************************
function :	send data
parameter:
    Data : Write data
******************************************************************************/
static void EPD_5IN65F_SendData(UBYTE Data)
{
    DEV_Digital_Write(EPD_DC_PIN, 1);
    DEV_Digital_Write(EPD_CS_PIN, 0);
    DEV_SPI_WriteByte(Data);
    DEV_Digital_Write(EPD_CS_PIN, 1);
}


static bool waitBusy(const char *stage, int level, uint32_t timeoutMs) {
    const uint32_t start = millis();
    while (DEV_Digital_Read(EPD_BUSY_PIN) != level) {
        if (millis() - start >= timeoutMs) {
            Serial.printf("BUSY timeout stage=%s expected=%d\n", stage, level);
            return false;
        }
        delay(1);
    }
    Serial.printf("BUSY %s %lu ms\n", stage, (unsigned long)(millis() - start));
    return true;
}

static void setResolution() {
    EPD_5IN65F_SendCommand(0x61);
    EPD_5IN65F_SendData(0x02);
    EPD_5IN65F_SendData(0x58);
    EPD_5IN65F_SendData(0x01);
    EPD_5IN65F_SendData(0xC0);
}

static bool initPanel() {
    EPD_5IN65F_Reset();
    if (!waitBusy("reset", HIGH, 5000)) return false;
    EPD_5IN65F_SendCommand(0x00);
    EPD_5IN65F_SendData(0xEF);
    EPD_5IN65F_SendData(0x08);
    EPD_5IN65F_SendCommand(0x01);
    EPD_5IN65F_SendData(0x37);
    EPD_5IN65F_SendData(0x00);
    EPD_5IN65F_SendData(0x23);
    EPD_5IN65F_SendData(0x23);
    EPD_5IN65F_SendCommand(0x03);
    EPD_5IN65F_SendData(0x00);
    EPD_5IN65F_SendCommand(0x06);
    EPD_5IN65F_SendData(0xC7);
    EPD_5IN65F_SendData(0xC7);
    EPD_5IN65F_SendData(0x1D);
    EPD_5IN65F_SendCommand(0x30);
    EPD_5IN65F_SendData(0x3C);
    EPD_5IN65F_SendCommand(0x41);
    EPD_5IN65F_SendData(0x00);
    EPD_5IN65F_SendCommand(0x50);
    EPD_5IN65F_SendData(0x37);
    EPD_5IN65F_SendCommand(0x60);
    EPD_5IN65F_SendData(0x22);
    setResolution();
    EPD_5IN65F_SendCommand(0xE3);
    EPD_5IN65F_SendData(0xAA);
    DEV_Delay_ms(100);
    EPD_5IN65F_SendCommand(0x50);
    EPD_5IN65F_SendData(0x37);
    return true;
}

static bool stopPanel() {
    // Do not send further display commands to a controller in an unknown state.
    DEV_Digital_Write(EPD_CS_PIN, HIGH);
    DEV_Digital_Write(EPD_RST_PIN, LOW);
    stopped = true;
    Serial.println("STOP: check panel and power before restarting");
    return false;
}

bool display565(const frame565::Source &src, bool flip, uint32_t expectedCrc) {
    using namespace frame565;
    if (!displayReady565()) return false;
    const Result raw = scan(src, false);
    if (raw.status != Status::Ok || raw.crc != expectedCrc) {
        Serial.printf("Reject frame status=%d row=%u crc=%08lX expected=%08lX\n",
                      int(raw.status), unsigned(raw.row), (unsigned long)raw.crc,
                      (unsigned long)expectedCrc);
        return false;
    }
    const Result target = flip ? scan(src, true) : raw;
    if (target.status != Status::Ok) return false;
    Serial.printf("5.65F 600x448 bytes=%u flip=%d raw=%08lX target=%08lX\n",
                  unsigned(FrameBytes), flip, (unsigned long)raw.crc, (unsigned long)target.crc);

    if (!initPanel()) return stopPanel();
    setResolution();
    EPD_5IN65F_SendCommand(0x10);
    const Result sent = scan(src, flip, EPD_5IN65F_SendData);
    if (sent.status != Status::Ok || sent.crc != target.crc) {
        Serial.printf("Abort before refresh row=%u crc=%08lX\n",
                      unsigned(sent.row), (unsigned long)sent.crc);
        return stopPanel();
    }

    EPD_5IN65F_SendCommand(0x04);
    if (!waitBusy("power-on", HIGH, 10000)) return stopPanel();
    EPD_5IN65F_SendCommand(0x12);
    // Require the refresh busy pulse, not just a stale HIGH after power-on.
    if (!waitBusy("refresh-start", LOW, 3000) ||
        !waitBusy("refresh-end", HIGH, 90000)) return stopPanel();
    EPD_5IN65F_SendCommand(0x02);
    if (!waitBusy("power-off", LOW, 10000)) return stopPanel();
    DEV_Delay_ms(200);
    EPD_5IN65F_SendCommand(0x07);
    EPD_5IN65F_SendData(0xA5);
    DEV_Delay_ms(100);
    DEV_Digital_Write(EPD_RST_PIN, LOW);
    lastAttemptEnd = millis();
    Serial.println("Refresh sequence complete; sleeping");
    return true;
}
