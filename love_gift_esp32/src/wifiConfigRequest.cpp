#include <HTTPClient.h>
#include <ArduinoJson.h>
#include "wifiConfig.h"

WifiConfig sendRequestGetWifiConfig()
{

    WifiConfig result = {0, "", "", "", false};
    HTTPClient http;

    // 配置请求URL
    http.begin("http://122.51.254.168:9995/server/wifiConfig/get?deviceId=love-num-01");

    // 发送GET请求
    int httpResponseCode = http.GET();
    Serial.print("HTTP响应码: ");
    Serial.println(httpResponseCode);
    if (httpResponseCode <= 0)
    {
        return result;
    }

    // 请求成功
    String payload = http.getString();

    // 为JSON文档分配内存
    DynamicJsonDocument doc(512);

    // 解析JSON
    DeserializationError error = deserializeJson(doc, payload);

    if (error)
    {
        Serial.print("JSON解析失败: ");
        Serial.println(error.c_str());
        return result;
    }

    // 提取数据
    int code = doc["code"];
    const char *msg = doc["msg"];

    // 检查是否成功
    if (code != 0)
    {
        return result;
    }
    // 获取data对象
    JsonObject data = doc["data"];

    if (data.isNull())
    {
        return result;
    }

    result.id = data["id"] | 0;
    result.ssid = String(data["ssid"] | "");
    result.password = String(data["password"] | "");
    result.deviceId = String(data["deviceId"] | "");
    result.valid = true;

    Serial.println("数据解析成功:");
    Serial.print("ID: ");
    Serial.println(result.id);
    Serial.print("wifi帐号: ");
    Serial.println(result.ssid);

    http.end();
    return result;
}