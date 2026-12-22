#include "OTAUpdater.h"
#include <HTTPClient.h>
#include <Update.h>
#include <Preferences.h>
#include <ArduinoJson.h>  // 如果需要解析 JSON 响应

// 默认初始版本号
const String OTAUpdater::DEFAULT_VERSION = "1.0.0";

const String OTAUpdater::VERSION_CHECK_URL = "1.0.0";

void OTAUpdater::begin() {
    initializeVersion();
    Serial.println("OTAUpdater initialized. Current version: " + _currentVersion);
}

// 初始化版本号：优先从存储读取，否则使用默认版本
void OTAUpdater::initializeVersion() {
    String storedVersion = readVersionFromStorage();
    if (storedVersion.length() > 0) {
        _currentVersion = storedVersion;
        Serial.println("Loaded version from storage: " + _currentVersion);
    } else {
        _currentVersion = DEFAULT_VERSION;
        Serial.println("Using default version: " + _currentVersion);
        // 保存默认版本到存储
        saveVersionToStorage(_currentVersion);
    }
}

// 首次通电检查更新
bool OTAUpdater::checkAndUpdate() {
    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("WiFi not connected. Cannot check OTA.");
        return false;
    }
    
    // 构造带版本号参数的 URL
    String fullUrl = VERSION_CHECK_URL;
    if (fullUrl.indexOf('?') == -1) {
        fullUrl += "?version=" + _currentVersion;
    } else {
        fullUrl += "&version=" + _currentVersion;
    }
    
    Serial.println("Checking OTA update from: " + fullUrl);
    Serial.println("Current version: " + _currentVersion);
    
    HTTPClient http;
    http.begin(fullUrl);
    http.setTimeout(10000);  // 10秒超时
    
    int code = http.GET();
    
    if (code != HTTP_CODE_OK) {
        Serial.println("Failed to get OTA info, HTTP code: " + String(code));
        http.end();
        return false;
    }
    
    String payload = http.getString();
    http.end();
    
    // 处理服务器响应
    if (payload.length() == 0) {
        Serial.println("Empty response from server.");
        return false;
    }
    
    Serial.println("Server response: " + payload);
    
    // 解析固定格式的 JSON 响应
    DynamicJsonDocument doc(1024);
    DeserializationError error = deserializeJson(doc, payload);
    
    if (error) {
        Serial.println("Failed to parse JSON response: " + String(error.c_str()));
        return false;
    }
    
    // 检查必要字段是否存在
    if (!doc.containsKey("version") || !doc.containsKey("bin")) {
        Serial.println("Invalid JSON format: missing required fields");
        return false;
    }
    
    String serverVersion = doc["version"].as<String>();
    String binUrl = doc["bin"].as<String>();
    String updateExt = doc.containsKey("ext") ? doc["ext"].as<String>() : "";
    
    // 检查版本是否需要更新
    if (serverVersion == _currentVersion) {
        Serial.println("Already up to date. Version: " + _currentVersion);
        return false;
    }
    
    Serial.println("New version available: " + serverVersion);
    Serial.println("Current version: " + _currentVersion);
    if (updateExt.length() > 0) {
        Serial.println("Update description: " + updateExt);
    }
    Serial.println("Binary URL: " + binUrl);
    
    // 执行 OTA 更新
    bool success = triggerOTA(binUrl);
    if (success) {
        // OTA 成功后更新版本号（在重启前保存）
        _currentVersion = serverVersion;
        saveVersionToStorage(_currentVersion);
        Serial.println("Version updated to: " + _currentVersion);
    }
    
    return success;
}

// 手动触发 OTA 更新
bool OTAUpdater::triggerOTA(const String& binUrl) {
    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("WiFi not connected. Cannot start OTA.");
        return false;
    }
    
    Serial.println("Starting OTA update from: " + binUrl);
    
    HTTPClient http;
    http.begin(binUrl);
    http.setTimeout(30000);  // 30秒下载超时
    
    int code = http.GET();
    
    if (code != HTTP_CODE_OK) {
        Serial.println("Failed to download OTA binary, HTTP code: " + String(code));
        http.end();
        return false;
    }
    
    int contentLength = http.getSize();
    if (contentLength <= 0) {
        Serial.println("Invalid content length: " + String(contentLength));
        http.end();
        return false;
    }
    
    Serial.println("Firmware size: " + String(contentLength) + " bytes");
    
    WiFiClient* stream = http.getStreamPtr();
    
    if (!Update.begin(contentLength)) {
        Serial.printf("OTA begin failed: %s\n", Update.errorString());
        http.end();
        return false;
    }
    
    Serial.println("Updating firmware...");
    
    size_t written = 0;
    uint8_t buff[128];
    while (http.connected() && (written < contentLength)) {
        size_t available = stream->available();
        if (available) {
            size_t readBytes = stream->readBytes(buff, min(available, sizeof(buff)));
            written += Update.write(buff, readBytes);
            
            // 显示进度
            if (contentLength > 0) {
                int progress = (written * 100) / contentLength;
                static int lastProgress = -1;
                if (progress != lastProgress && progress % 10 == 0) {
                    Serial.printf("Progress: %d%%\n", progress);
                    lastProgress = progress;
                }
            }
        }
        delay(1);
    }
    
    http.end();
    
    if (written != contentLength) {
        Serial.printf("Written %d/%d bytes. Update failed!\n", written, contentLength);
        Update.abort();
        return false;
    }
    
    if (Update.end()) {
        if (Update.isFinished()) {
            Serial.println("OTA update completed successfully. Rebooting in 2 seconds...");
            delay(2000);
            ESP.restart();
            return true;
        } else {
            Serial.println("Update not finished. Something went wrong!");
            return false;
        }
    } else {
        Serial.printf("OTA Error: %s\n", Update.errorString());
        return false;
    }
}

// 获取当前版本号
String OTAUpdater::getCurrentVersion() const {
    return _currentVersion;
}

// 从存储读取版本号
String OTAUpdater::readVersionFromStorage() {
    Preferences prefs;
    prefs.begin("ota_mgr", true);  // 只读模式
    String version = prefs.getString("fw_ver", "");
    prefs.end();
    return version;
}

// 保存版本号到存储
void OTAUpdater::saveVersionToStorage(const String& version) {
    Preferences prefs;
    prefs.begin("ota_mgr", false);  // 读写模式
    prefs.putString("fw_ver", version);
    prefs.end();
    Serial.println("Saved firmware version: " + version);
}
