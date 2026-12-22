#include <HTTPClient.h>
#include <ArduinoJson.h>

long sendRequestAndParseJson()
{
    HTTPClient http;

    // 配置请求URL
    http.begin("http://122.51.254.168:9995/server/epaper/getEpaperStatus");

    // 发送GET请求
    int httpResponseCode = http.GET();
    Serial.print("HTTP响应码: ");
    Serial.println(httpResponseCode);
    if (httpResponseCode <= 0)
    {
        return (long)0L;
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
        return (long)0L;
    }

    // 提取数据
    int code = doc["code"];
    const char *msg = doc["msg"];

    // 检查是否成功
    if (code != 0)
    {
        return (long)0L;
    }
    // 获取data对象
    JsonObject data = doc["data"];

    if (data.isNull())
    {
        return (long)0L;
    }

    // 提取数据字段
    long id = data["id"];
    const char *fileName = data["fileName"];
    const char *path = data["path"];
    const char *binPath = data["binPath"];
    const char *updateTime = data["updateTime"];
    const char *createTime = data["createTime"];

    // 使用解析出的数据
    Serial.println("数据解析成功:");
    Serial.print("ID: ");
    Serial.println(id);
    Serial.print("文件名: ");
    Serial.println(fileName);
    Serial.print("路径: ");
    Serial.println(path);
    Serial.print("Bin路径: ");
    Serial.println(binPath);
    Serial.print("更新时间: ");
    Serial.println(updateTime);
    Serial.print("创建时间: ");
    Serial.println(createTime);

    return id;

    // 结束HTTP请求
    http.end();
}