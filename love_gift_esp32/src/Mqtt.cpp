#include <PubSubClient.h>
#include <WiFi.h>
#include "InitWifi.h"
#include "BinFileDownloader.h"
#include <ArduinoJson.h>
#include "inkScreen.h"


// MQTT配置
const char* MQTT_SERVER = "122.51.254.168";
const int MQTT_PORT = 1883;
const char* MQTT_CLIENT_ID = "esp32Publisher";
const int MQTT_MAX_RETRIES = 5;


WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);

bool connectMQTTWithRetry();
void mqttCallback(char* topic, byte* payload, unsigned int length);
void subscribeToTopics();


// MQTT主题
const char* MQTT_TOPIC_WIFI_CONFIG = "wifi_config/refresh";    // 接收WiFi配置
const char* MQTT_TOPIC_OTA_UPDATE = "ota/update";      // 接收OTA更新指令
const char* MQTT_TOPIC_DISPLAY_UPDATE = "ink_screen/refresh";     // 接收显示内容更新

void initMQTT() {
    Serial.println("Initializing MQTT client...");
    
    // 初始化MQTT客户端 (只有WiFi连接成功后才调用)
    mqttClient.setServer(MQTT_SERVER, MQTT_PORT);
    mqttClient.setCallback(mqttCallback);
    mqttClient.setKeepAlive(60);
    
    Serial.println("MQTT client initialization completed");
}

bool connectMQTTWithRetry() {
    for (int i = 0; i < MQTT_MAX_RETRIES; i++) {
        Serial.printf("MQTT connection attempt %d/%d...\n", i + 1, MQTT_MAX_RETRIES);

        // 打印WiFi状态和IP
        Serial.printf("WiFi status: %d, IP: %s\n", WiFi.status(), WiFi.localIP().toString().c_str());

        // 尝试连接MQTT
        if (mqttClient.connect(MQTT_CLIENT_ID)) {
            subscribeToTopics();
            return true;
        }else{
            Serial.println("MQTT connection failed!");
            
        }

        int rc = mqttClient.state();
        Serial.printf("MQTT connection failed! RC=%d\n", rc);

        // RC=-2 表示 TCP 连接失败，增加重连间隔
        if (rc == -2) {
            Serial.printf("TCP connection failed, retrying in %d ms...\n", MQTT_MAX_RETRIES);
        }

        delay(5000);
    }

    Serial.println("MQTT connection attempts exhausted, will retry in loop()");
    return false;
}


void mqttCallback(char* topic, byte* payload, unsigned int length) {
    // 将payload转换为字符串
    String message;
    for (unsigned int i = 0; i < length; i++) {
        message += (char)payload[i];
    }
    
    Serial.println("MQTT message received on topic: " + String(topic));
    Serial.println("Message: " + message);
    

    
    // 处理不同主题的消息
    if (strcmp(topic, MQTT_TOPIC_WIFI_CONFIG) == 0) {
        Serial.println("处理wifi消息 Message: " + message);

        DynamicJsonDocument doc(512);

        // 解析JSON
        DeserializationError error = deserializeJson(doc, payload);

            if (error)
        {
            Serial.print("JSON解析失败: ");
            Serial.println(error.c_str());
            return ;
        }


        String ssid = String(doc["ssid"] | "");
        String password = String(doc["password"] | "");

        connectAndSaveWiFi(ssid,password);
      
    }
    else if (strcmp(topic, MQTT_TOPIC_OTA_UPDATE) == 0) {
        Serial.println("处理OTA更新消息 Message: " + message);
    }
    else if (strcmp(topic, MQTT_TOPIC_DISPLAY_UPDATE) == 0) {

    int value = message.toInt();  // String 转 int
      if (downloadAndSaveFile(value)) {
          loadDataBin();

          cleanData();
      } else {
          Serial.println("下载失败");
      }
    }
}

void subscribeToTopics() {

     Serial.println("subscribeToTopics");
    if (!mqttClient.subscribe(MQTT_TOPIC_WIFI_CONFIG))
        Serial.println("Failed to subscribe wifi_config/refresh failed");

    if (!mqttClient.subscribe(MQTT_TOPIC_DISPLAY_UPDATE))
        Serial.println("Failed to subscribe ink_screen/refresh failed");

    if (!mqttClient.subscribe(MQTT_TOPIC_OTA_UPDATE))
        Serial.println("Failed to subscribe ota/update failed");
}


