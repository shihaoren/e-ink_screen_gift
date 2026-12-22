
#include <Arduino.h>
#include <stdlib.h>
#include "DEV_Config.h"
#include "epeparStatus.h"
#include "BinFileDownloader.h"
#include "EPD.h"
#include "GUI_Paint.h"

UBYTE *gImage_5in65f = NULL;

void initInkScreen() {
    
      long id = sendRequestAndParseJson();
      Serial.println(id);

      if (id == 0)
      {
        Serial.println("没有需要更新的！");
        return;
      }
      

      if (downloadAndSaveFile(id)) {
          loadDataBin();

          cleanData();
      } else {
          Serial.println("下载失败");
      }
}
