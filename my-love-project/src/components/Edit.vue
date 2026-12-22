<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import type {WifiConfig} from "@/Interface/WifiConfig.ts";
import type {InkScreen} from "@/Interface/InkScreen.ts";
import {useInkStore} from "@/stores/Ink.ts";
import service from "@/utils/request.ts";

const wifiConfig = ref<WifiConfig>({
  ssid: undefined,
  password: undefined,
  deviceId: "love-num-01",
});

const inkScreen = ref<InkScreen>({});

const router = useRouter();
const imagePreview = ref<string>("");
const fileInput = ref<HTMLInputElement | null>(null);

// WiFi配置提交
const submit = async () => {
  if (!wifiConfig.value.ssid || !wifiConfig.value.password) {
    alert("请填写完整的WiFi信息");
    return;
  }
  saveWifiConfig(wifiConfig.value);
};

const saveWifiConfig =  (info: WifiConfig) => {
  service.post("/server/wifiConfig/save",info).then(res => {
    console.log(res);
    alert("WiFi配置提交成功！");
  })
}

// 图片选择处理（本地预览）
const handleImageUpload = (event: Event) => {
  const target = event.target as HTMLInputElement;
  const file = target.files?.[0];

  if (!file) return;

  // 检查文件类型
  if (!file.type.startsWith('image/')) {
    alert("请选择图片文件");
    return;
  }

  // 检查文件大小 (限制为5MB)
  if (file.size > 5 * 1024 * 1024) {
    alert("图片大小不能超过5MB");
    return;
  }

  // 直接读取文件并预览，无需上传
  const reader = new FileReader();
  reader.onload = (e) => {
    const result = e.target?.result as string;
    imagePreview.value = result;
    inkScreen.value.img = result;
  };

  reader.readAsDataURL(file);
};

// 触发文件选择
const triggerImageUpload = () => {
  fileInput.value?.click();
};

// 删除图片
const removeImage = () => {
  imagePreview.value = "";
  inkScreen.value.img = undefined;
  if (fileInput.value) {
    fileInput.value.value = "";
  }
};
// 预览页面跳转
const goPreview = () => {
  if (!inkScreen.value.title && !inkScreen.value.text && !inkScreen.value.img) {
    alert("请至少填写标题、正文或上传图片");
    return;
  }
  const inkStore = useInkStore()
  inkStore.setData(inkScreen.value)
  router.push({ name: 'inkscreen-preview' })
};
</script>

<template>
  <div class="container">

    <!-- WiFi配置卡片 -->
    <div class="config-card wifi-card">
      <div class="card-header">
        <div class="header-icon wifi-icon">📶</div>
        <div class="header-content">
          <h2 class="card-title">WiFi网络配置</h2>
          <p class="card-description">设置设备的网络连接信息</p>
        </div>
      </div>

      <div class="form-content">
        <div class="input-group">
          <label for="ssid" class="input-label">网络名称(SSID)</label>
          <input
              id="ssid"
              type="text"
              class="form-input"
              placeholder="请输入WiFi网络名称"
              v-model="wifiConfig.ssid"
          />
        </div>

        <div class="input-group">
          <label for="password" class="input-label">网络密码</label>
          <input
              id="password"
              type="password"
              class="form-input"
              placeholder="请输入WiFi密码"
              v-model="wifiConfig.password"
          />
        </div>

        <div class="device-info">
          <span class="device-label">设备ID:</span>
          <span class="device-id">{{ wifiConfig.deviceId }}</span>
        </div>

        <div class="button-group">
          <button type="button" class="btn btn-primary" @click="submit">
            <span class="btn-icon">🔗</span>
            连接网络
          </button>
        </div>
      </div>
    </div>

    <!-- 墨水屏配置卡片 -->
    <div class="config-card inkscreen-card">
      <div class="card-header">
        <div class="header-icon screen-icon">🖥️</div>
        <div class="header-content">
          <h2 class="card-title">墨水屏内容配置</h2>
          <p class="card-description">自定义您的显示内容</p>
        </div>
      </div>

      <div class="form-content">
        <!-- 图片选择区域 -->
        <div class="upload-section">
          <label class="input-label">显示图片</label>
          <div class="image-upload-area" @click="triggerImageUpload" v-if="!imagePreview">
            <div class="upload-placeholder">
              <div class="upload-icon">📷</div>
              <p class="upload-text">点击选择图片</p>
              <p class="upload-hint">支持 JPG, PNG 格式，最大 5MB</p>
            </div>
          </div>

          <!-- 图片预览 -->
          <div class="image-preview" v-if="imagePreview">
            <img :src="imagePreview" alt="预览图片" class="preview-img">
            <div class="image-actions">
              <button class="btn-icon-small btn-change" @click="triggerImageUpload">
                🔄 更换
              </button>
              <button class="btn-icon-small btn-remove" @click="removeImage">
                🗑️删除
              </button>
            </div>
          </div>
          <input
              ref="fileInput"
              type="file"
              accept="image/*"
              @change="handleImageUpload"
              style="display: none"
          />
        </div>
        <div class="input-group">
          <label for="title" class="input-label">显示标题</label>
          <input
              id="title"
              type="text"
              class="form-input"
              placeholder="请输入标题内容"
              v-model="inkScreen.title"
          />
        </div>

        <div class="input-group">
          <label for="content" class="input-label">正文内容</label>
          <textarea
              id="content"
              class="form-textarea"
              rows="4"
              placeholder="请输入正文内容"
              v-model="inkScreen.text"
          ></textarea>
        </div>

        <div class="button-group">
          <button type="button" class="btn btn-secondary" @click="goPreview">
            <span class="btn-icon">👁️</span>
            预览效果
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
* {
  box-sizing: border-box;
}

.container {
  max-width: 1800px;
  margin: 0 auto;
  padding: 2rem 1rem;
  background: linear-gradient(135deg, #ffffff 0%, #ffffff 100%);
  min-height: 100vh;
  width: 1000px;
  border-radius: 2rem;
}

.page-header {
  text-align: center;
  margin-bottom: 3rem;
  color: #020202;
}

.page-title {
  font-size: 2.5rem;
  font-weight: 700;
  margin-bottom: 0.5rem;
  text-shadow: 0 2px 4px rgba(0,0,0,0.3);
}

.page-subtitle {
  font-size: 1.1rem;
  opacity: 0.9;
  margin: 0;
}

.config-card {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-radius: 2rem;
  padding: 2rem;
  margin-bottom: 2rem;
  box-shadow: 0 20px 40px rgba(0,0,0,0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  transition: all 0.3s ease;
}

.config-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 25px 50px rgba(0,0,0,0.15);
}

.card-header {
  display: flex;
  align-items: center;
  margin-bottom: 2rem;
  padding-bottom: 1rem;
  border-bottom: 2px solid rgba(102, 126, 234, 0.1);
}

.header-icon {
  font-size: 2.5rem;
  margin-right: 1rem;
  width: 60px;
  height: 60px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.wifi-icon {
  background: linear-gradient(135deg, #4CAF50, #45a049);
}

.screen-icon {
  background: linear-gradient(135deg, #2196F3, #1976D2);
}

.header-content {
  flex: 1;
}

.card-title {
  font-size: 1.5rem;
  font-weight: 600;
  margin: 0 0 0.25rem 0;
  color: #333;
}

.card-description {
  color: #666;
  margin: 0;
  font-size: 0.95rem;
}

.form-content {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.input-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.input-label {
  font-weight: 600;
  color: #555;
  font-size: 0.95rem;
}

.form-input, .form-textarea {
  padding: 1rem 1.25rem;
  border: 2px solid #e1e8ed;
  border-radius: 1rem;
  font-size: 1rem;
  transition: all 0.3s ease;
  background: rgba(255, 255, 255, 0.8);
  font-family: inherit;
}

.form-input:focus, .form-textarea:focus {
  outline: none;
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
  background: white;
}

.form-textarea {
  resize: vertical;
  min-height: 100px;
}

.device-info {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 1rem;
  background: rgba(102, 126, 234, 0.05);
  border-radius: 1rem;
  border-left: 4px solid #667eea;
}

.device-label {
  font-weight: 600;
  color: #555;
}

.device-id {
  font-family: 'Courier New', monospace;
  background: rgba(102, 126, 234, 0.1);
  padding: 0.25rem 0.5rem;
  border-radius: 0.5rem;
  font-size: 0.9rem;
}

.upload-section {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.image-upload-area {
  border: 3px dashed #ddd;
  border-radius: 1rem;
  padding: 3rem 2rem;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s ease;
  background: rgba(248, 249, 250, 0.8);
}

.image-upload-area:hover {
  border-color: #667eea;
  background: rgba(102, 126, 234, 0.05);
  transform: translateY(-2px);
}

.upload-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
}

.upload-icon {
  font-size: 3rem;
  margin-bottom: 0.5rem;
}

.upload-text {
  font-size: 1.1rem;
  font-weight: 600;
  color: #333;
  margin: 0;
}

.upload-hint {
  color: #666;
  margin: 0;
  font-size: 0.9rem;
}

.image-preview {
  position: relative;
  border-radius: 1rem;
  overflow: hidden;
  box-shadow: 0 8px 16px rgba(0,0,0,0.1);
}

.preview-img {
  width: 100%;
  height: auto;
  max-height: 300px;
  object-fit: cover;
  display: block;
}

.image-actions {
  position: absolute;
  top: 1rem;
  right: 1rem;
  display: flex;
  gap: 0.5rem;
}

.btn-icon-small {
  padding: 0.5rem 1rem;
  border: none;
  border-radius: 0.5rem;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
  backdrop-filter: blur(10px);
}

.btn-change {
  background: rgba(33, 150, 243, 0.9);
  color: white;
}

.btn-change:hover {
  background: rgba(25, 118, 210, 0.95);
  transform: scale(1.05);
}

.btn-remove {
  background: rgba(244, 67, 54, 0.9);
  color: white;
}

.btn-remove:hover {
  background: rgba(211, 47, 47, 0.95);
  transform: scale(1.05);
}

.button-group {
  display: flex;
  justify-content: flex-end;
  gap: 1rem;
  margin-top: 1rem;
}

.btn {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 1rem 2rem;
  border: none;
  border-radius: 1rem;
  font-size: 1.1rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.3s ease;
  box-shadow: 0 4px 15px rgba(0,0,0,0.1);
}

.btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 25px rgba(0,0,0,0.2);
}

.btn-primary {
  background: linear-gradient(135deg, #4CAF50, #45a049);
  color: white;
}

.btn-secondary {
  background: linear-gradient(135deg, #2196F3, #1976D2);
  color: white;
}

.btn-icon {
  font-size: 1.2rem;
}

@media (max-width: 768px) {
  .container {
    padding: 1rem 0.5rem;
    max-width: 800px;
    width: 100%;
  }

  .config-card {
    padding: 1.5rem;
    border-radius: 1.5rem;
  }

  .page-title {
    font-size: 2rem;
  }

  .card-header {
    flex-direction: column;
    text-align: center;
    gap: 1rem;
  }

  .header-icon {
    margin-right: 0;
  }

  .button-group {
    justify-content: center;
  }

  .btn {
    width: 100%;
    justify-content: center;
  }

  .image-actions {
    position: static;
    margin-top: 1rem;
    justify-content: center;
  }
}
</style>