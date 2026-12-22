#include <Arduino.h>

#include "DEV_Config.h"
#include <stdlib.h>
#include <WiFi.h>
#include "epeparStatus.h"
#include "initWifi.h"
#include "mqtt.h"
#include "OTAUpdater.h"
#include "inkScreen.h"

OTAUpdater ota;

void setup() {
    Serial.begin(115200); 
    delay(1000);   
    Serial.println("=== ESP32 E-Ink Display System Starting ===");
     // 1. 基础系统初始化
    DEV_Module_Init();
    initWifi();

    // 3. 初始化MQTT客户端 (WiFi连接成功后初始化)
    // initMQTT();

    // ota更新
    // ota.begin(); // 初始版本号
    // ota.checkAndUpdate();

    // 获取墨水屏内容
    initInkScreen();
}

void loop() {
    // if (!mqttClient.connected()) {
    //     Serial.println("MQTT disconnected, reconnecting...");
    //     connectMQTTWithRetry(); // 内部会重新订阅
    // }
    // mqttClient.loop(); // 处理消息

    initWifi();
    delay(2000);

   
    initInkScreen();
    delay(20000);



}


