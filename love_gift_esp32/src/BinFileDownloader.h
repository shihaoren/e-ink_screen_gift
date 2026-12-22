#ifndef BIN_FILE_DOWNLOADER_H
#define BIN_FILE_DOWNLOADER_H

#include <WiFi.h>
#include <HTTPClient.h>
#include <Arduino.h>
#include <SPIFFS.h>
#include <DEV_Config.h>




void loadDataBin();
void cleanData();
bool downloadAndSaveFile(int id);


#endif // BIN_FILE_DOWNLOADER_H
