#pragma once
#include <Arduino.h> 

void initWifi();

bool connectAndSaveWiFi(const String& ssid, const String& password);