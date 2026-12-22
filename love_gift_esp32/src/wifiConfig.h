#ifndef __WIFI_CONFIG_H__
#define __WIFI_CONFIG_H__

#include <Arduino.h>

struct WifiConfig {
    long id;
    String ssid;
    String password;
    String deviceId;
    bool valid;
};

#endif
