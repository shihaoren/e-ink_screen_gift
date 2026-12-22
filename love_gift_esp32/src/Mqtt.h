#pragma once
#include <Arduino.h>
#include <PubSubClient.h>
#include <WiFi.h>

// MQTT 客户端对象声明（extern）
extern WiFiClient wifiClient;
extern PubSubClient mqttClient;

// MQTT函数声明
void initMQTT();
bool connectMQTTWithRetry();
void mqttCallback(char* topic, byte* payload, unsigned int length);
void subscribeToTopics();