#pragma once
#include <Arduino.h>
#include <WiFi.h>

class OTAUpdater {
public:
    OTAUpdater() = default;
    
    // 初始化 OTAUpdater，内部自动管理版本号
    void begin();
    
    // 检查是否有更新（首次通电调用）
    // versionCheckUrl: 服务端接口地址，会自动附加当前版本号参数
    bool checkAndUpdate();
    
    // 手动触发 OTA 更新（MQTT 调用）
    bool triggerOTA(const String& binUrl);
    
    // 获取当前版本号（供外部查询使用）
    String getCurrentVersion() const;

private:
    static const String DEFAULT_VERSION;  // 默认初始版本号
    
    static const String VERSION_CHECK_URL;  // 默认版本检查 URL
    String _currentVersion;
    
    // 内部版本号管理函数
    void initializeVersion();
    String readVersionFromStorage();
    void saveVersionToStorage(const String& version);
    
};