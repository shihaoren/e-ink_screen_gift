#include <WiFi.h>
#include <Preferences.h>
#include "wifiConfigRequest.h"
// ============================================================================
// 全局变量
// ============================================================================

Preferences preferences;

const int WIFI_MAX_RETRIES = 3;
const int API_MAX_RETRIES = 3;

// 默认WiFi配置
const char* DEFAULT_SSID = "tomcat";
const char* DEFAULT_PASS = "123456789";

bool connectAndSaveWiFi(const String& ssid, const String& password);
void updateWiFiConfig();
bool connectWiFiWithRetry();
bool tryConnectWiFi(const String& ssid, const String& password, int maxRetries);
bool isCurrentWiFiConfig(const String& ssid, const String& password);
void initWifi(){
     // 2. WiFi连接
    if (!connectWiFiWithRetry()) {
        Serial.println("WiFi connection failed. System halted.");
        while(true) { 
            delay(1000);
            // 可以添加看门狗喂狗
        }
    }
    Serial.println("WiFi connected: " + WiFi.SSID());
    Serial.println("IP address: " + WiFi.localIP().toString());

    updateWiFiConfig();
}


// ==================== 核心函数 ====================
bool connectAndSaveWiFi(const String& ssid, const String& password) {
    if (tryConnectWiFi(ssid, password, WIFI_MAX_RETRIES)) {

   
        return true;
    }
    Serial.println("WiFi connection failed, not saving");
    return false;
}

// ==================== 优先使用保存/默认WiFi ====================
bool connectWiFiWithRetry() {
    preferences.begin("wifi", true);  // true = 只读
    String savedSSID = preferences.getString("wifi_ssid", "");
    String savedPass = preferences.getString("wifi_pass", "");
    preferences.end();
    // 优先尝试保存的 WiFi
    if (savedSSID != "") {

        if (isCurrentWiFiConfig(savedSSID, savedPass)) {
            Serial.println("New WiFi config is same as current, no need to reconnect");
            return true;
        }

        Serial.println("Trying saved WiFi: " + savedSSID);
        if (tryConnectWiFi(savedSSID, savedPass, WIFI_MAX_RETRIES)) {
            return true;
        }
        Serial.println("Saved WiFi failed, trying default...");
    }

    // 尝试默认 WiFi
    Serial.println("Trying default WiFi: " + String(DEFAULT_SSID));
    return tryConnectWiFi(DEFAULT_SSID, DEFAULT_PASS, WIFI_MAX_RETRIES);
}

// ==================== 低级连接函数 ====================
bool tryConnectWiFi(const String& ssid, const String& password, int maxRetries) {
    WiFi.mode(WIFI_STA);
    WiFi.begin(ssid.c_str(), password.c_str());

    for (int i = 0; i < maxRetries; i++) {
        Serial.print("Connecting to WiFi ssid: " + ssid + " attempt " + String(i+1) + "/" + String(maxRetries) + " ... ");
        int timeout = 20; // 20秒超时
        while (WiFi.status() != WL_CONNECTED && timeout > 0) {
            delay(1000);
            Serial.print(".");
            timeout--;
        }
        if (WiFi.status() == WL_CONNECTED) {
            Serial.println(" Connected!");
            return true;
        }
        Serial.println(" Failed!");
        if (i < maxRetries - 1) delay(2000);
    }

    WiFi.disconnect();
    return false;
}

// ==================== API获取最新WiFi ====================
// ==================== API获取最新WiFi ====================
void updateWiFiConfig() {
    Serial.println("Checking for WiFi configuration updates...");

    for (int i = 0; i < API_MAX_RETRIES; i++) {
        WifiConfig wifiConfig = sendRequestGetWifiConfig();
        if (wifiConfig.valid) {
            // 检查新配置是否与当前配置相同
            if (isCurrentWiFiConfig(wifiConfig.ssid, wifiConfig.password)) {
                Serial.println("New WiFi config is same as current, no need to reconnect");
                return;
            }

            preferences.begin("wifi", false);  // false = 可读写
            preferences.putString("wifi_ssid", wifiConfig.ssid);
            preferences.putString("wifi_pass", wifiConfig.password);
            preferences.end();  // 写完记得结束
    
            Serial.println("New WiFi config detected, attempting to connect...");
            if (connectAndSaveWiFi(wifiConfig.ssid, wifiConfig.password)) {
                Serial.println("Successfully switched to new WiFi and saved configuration");
                return;
            } else {
                Serial.println("Failed to connect to new WiFi, removing it from preferences");
                preferences.begin("wifi", false);
                preferences.remove("wifi_ssid");
                preferences.remove("wifi_pass");
                preferences.end();
                return;
            }
        }
        delay(1000);
    }
    Serial.println("Failed to get WiFi config from API after retries");
}

// ==================== 检查是否为当前WiFi配置 ====================
bool isCurrentWiFiConfig(const String& ssid, const String& password) {
    // 检查是否与当前连接的WiFi相同
    if (WiFi.status() == WL_CONNECTED && WiFi.SSID() == ssid) {
        // 还需要检查密码是否相同
        // 由于无法直接获取当前WiFi密码，我们通过检查保存的配置来判断
        preferences.begin("wifi", true);  // true = 只读
        String savedSSID = preferences.getString("wifi_ssid", "");
        String savedPass = preferences.getString("wifi_pass", "");
        preferences.end();
        
        // 如果当前连接的是保存的WiFi，比较保存的密码
        if (savedSSID == ssid && savedPass == password) {
            return true;
        }
        
        // 如果当前连接的是默认WiFi，比较默认密码
        if (ssid == DEFAULT_SSID && password == DEFAULT_PASS) {
            return true;
        }
    }
    
    return false;
}