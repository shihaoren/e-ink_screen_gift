#include "BinFileDownloader.h"
#include "utility/EPD_5in65f.h"
#include "GUI_Paint.h"

#define EPD_WIDTH 600
#define EPD_HEIGHT 448

unsigned char buf[EPD_5IN65F_WIDTH/2];

char MAGIC_NUMBER[10] = "HELL0";

void EPD_5IN65F_SendCommand(UBYTE Reg)
{
    DEV_Digital_Write(EPD_DC_PIN, 0);
    DEV_Digital_Write(EPD_CS_PIN, 0);
    DEV_SPI_WriteByte(Reg);
    DEV_Digital_Write(EPD_CS_PIN, 1);
}

void EPD_5IN65F_SendData(UBYTE Data)
{
    DEV_Digital_Write(EPD_DC_PIN, 1);
    DEV_Digital_Write(EPD_CS_PIN, 0);
    DEV_SPI_WriteByte(Data);
    DEV_Digital_Write(EPD_CS_PIN, 1);
}

void EPD_5IN65F_BusyHigh(void) // If BUSYN=0 then waiting
{
    while (!(DEV_Digital_Read(EPD_BUSY_PIN)));
}

void EPD_5IN65F_BusyLow(void) // If BUSYN=1 then waiting
{
    while (DEV_Digital_Read(EPD_BUSY_PIN));
}

int readDataFromPosition(uint32_t position, u_int32_t length)
{
    File file = SPIFFS.open("/data.bin", FILE_READ);

    if (!file)
    {
        Serial.println("Failed to open file for reading");
        return 0;
    }
    // 跳转到指定位置
    if (file.seek(position * sizeof(unsigned char)))
    {
        // 创建一个缓存数组存放读取的数据
        int bytesRead = file.read(buf, length * sizeof(unsigned char)); // 从文件中读取数据
        return 1;
    }
    else
    {
        Serial.println("Failed to seek to position");
        return 0;
    }
    file.close();
    return 1;
}


void loadDataBin()
{
    Serial.println("==== EPD loadDataBin() start ====");
   DEV_Module_Init();
    EPD_5IN65F_Init();

    DEV_Delay_ms(100);
    // printf("e-Paper Init and Clear...\r\n");
    Serial.println("begin to show....");
    Paint_SetScale(7);
    UWORD i = 0, j = 0;
    EPD_5IN65F_SendCommand(0x61); // Set Resolution setting
    EPD_5IN65F_SendData(0x02);
    EPD_5IN65F_SendData(0x58);
    EPD_5IN65F_SendData(0x01);
    EPD_5IN65F_SendData(0xC0);
    EPD_5IN65F_SendCommand(0x10);
    for (i = 0; i < EPD_HEIGHT; i++)
    {
        readDataFromPosition(i * EPD_WIDTH / 2, EPD_WIDTH / 2);
        for (j = 0; j < EPD_WIDTH / 2; j++)
        {
            EPD_5IN65F_SendData(buf[j]);
        }
    }

    EPD_5IN65F_SendCommand(0x04); // 0x04
    EPD_5IN65F_BusyHigh();
    EPD_5IN65F_SendCommand(0x12); // 0x12
    EPD_5IN65F_BusyHigh();
    EPD_5IN65F_SendCommand(0x02); // 0x02
    EPD_5IN65F_BusyLow();
    DEV_Delay_ms(200);
    EPD_5IN65F_Sleep();
    Serial.println("End to show....");
   
}


void cleanData()
{
    Serial.println("Removing /data.bin from SPIFFS...");
    if (SPIFFS.remove("/data.bin"))
    {
        Serial.println("File removed successfully.");
    }
    else
    {
        Serial.println("No such file or failed to remove.");
    }
}


bool downloadAndSaveFile(int id)
{

   if (WiFi.status() != WL_CONNECTED) {
        Serial.println("WiFi 未连接");
        return false;
    }

    if (!SPIFFS.begin(true))
    {
        Serial.println("An Error has occurred while mounting SPIFFS");
            return false;
    }
    Serial.println("begin download file");

    HTTPClient http;
    String url = "http://122.51.254.168:9995/server/epaper/bin?id=" + String(id);
    Serial.printf("开始下载: %s\n", url.c_str());
    http.begin(url);
    int httpCode = http.GET();
    if (httpCode > 0)
    {
        // save file
        File file = SPIFFS.open("/data.bin", FILE_WRITE);
        // file found at server
        u_int32_t have_read = 0;
        uint8_t flag = 0;
        if (httpCode == HTTP_CODE_OK)
        {
            int len = http.getSize();
            int buff_size = 8128;
            unsigned char *buff = (unsigned char *)malloc(buff_size);
            WiFiClient *stream = http.getStreamPtr();
            while (http.connected() && (len > 0 || len == -1))
            {
                // Available limited to 16328 bytes. Might be TLS segementation.
                size_t size = stream->available();
                if (size)
                {
                    int c = stream->readBytes(buff, ((size > buff_size) ? buff_size : size));
                    file.write(buff, c);
                    if (len > 0)
                    {
                        len -= c;
                    }
                }
                delay(1);
            }
            file.close();
            free(buff);
        }
    }
    Serial.println("download success");
    http.end();
    delay(1500);
    return true;
}

