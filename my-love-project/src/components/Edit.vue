<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useInkStore } from '@/stores/Ink'
import photoIllustration from '@/assets/gift-photo.svg'
import Wifi from '@/wifi/Wifi.vue'

const router = useRouter()
const route = useRoute()
const configuring = computed(() => route.name === 'inkscreen-wifi')
const inkScreen = useInkStore().inkScreenData
const fileInput = ref<HTMLInputElement>()
const error = ref('')
const reading = ref(false)
const dragging = ref(false)
const characterCount = computed(() => Array.from(inkScreen.text ?? '').length)
let reader: FileReader | undefined

function selectPhoto(file?: File) {
  dragging.value = false
  if (!file || reading.value) return
  if (!['image/jpeg', 'image/png'].includes(file.type) || !file.size || file.size > 5 * 1024 * 1024) {
    error.value = '请选择不超过 5 MB 的 JPG 或 PNG 图片。'
    return
  }

  error.value = ''
  reading.value = true
  const next = new FileReader()
  reader = next
  next.onload = async () => {
    const photo = new Image()
    photo.src = String(next.result)
    try {
      await photo.decode()
      if (reader === next) inkScreen.img = photo.src
    } catch {
      error.value = '照片读取失败，请重新选择。'
    } finally {
      reading.value = false
    }
  }
  next.onerror = () => {
    error.value = '照片读取失败，请重新选择。'
    reading.value = false
  }
  next.readAsDataURL(file)
}

function handleImageUpload(event: Event) {
  const input = event.target as HTMLInputElement
  selectPhoto(input.files?.[0])
  input.value = ''
}

function removeImage() {
  inkScreen.img = undefined
  error.value = ''
}

function goPreview() {
  if (reading.value) return
  if (!inkScreen.title?.trim() && !inkScreen.text?.trim() && !inkScreen.img) {
    error.value = '先选一张照片，或写下标题、正文。'
    return
  }
  router.push({ name: 'inkscreen-preview' })
}

onBeforeUnmount(() => {
  reader?.abort()
  reader = undefined
})
</script>

<template>
  <div class="gift-editor">
    <form v-if="!configuring" class="editor-sheet" @submit.prevent="goPreview" @input="error = ''">
      <div class="composition">
        <section class="photo-field" aria-labelledby="photo-label">
          <h2 id="photo-label">礼物照片 <small>可选</small></h2>
          <input ref="fileInput" type="file" accept="image/jpeg,image/png" hidden @change="handleImageUpload" />
          <div class="photo-area" :class="{ dragging }" :aria-busy="reading"
               @dragover.prevent="dragging = true" @dragleave="dragging = false"
               @drop.prevent="selectPhoto($event.dataTransfer?.files[0])">
            <button v-if="!inkScreen.img" type="button" class="choose-photo" :disabled="reading"
                    aria-label="选择照片" @click="fileInput?.click()">
              <img class="illustration" :src="photoIllustration" alt="" draggable="false" />
              <strong>
                <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>
                {{ reading ? '正在读取…' : dragging ? '松开添加照片' : '选择照片' }}
              </strong>
              <span class="photo-hint"><span class="drag-hint">支持拖放 · </span>JPG / PNG · 最大 5 MB</span>
            </button>
            <template v-else>
              <img :src="inkScreen.img" alt="已选照片" class="photo" draggable="false" />
              <div class="photo-actions">
                <button type="button" :disabled="reading" @click="fileInput?.click()">
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M3 7h17l-4-4m5 14H4l4 4"/>
                  </svg>
                  更换
                </button>
                <button type="button" aria-label="删除图片" :disabled="reading" @click="removeImage">
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M3 6h18M9 6V3h6v3m4 0-1 15H6L5 6m5 4v7m4-7v7"/>
                  </svg>
                  移除
                </button>
              </div>
            </template>
          </div>
        </section>

        <div class="writing">
          <div>
            <label for="title">标题</label>
            <input id="title" v-model="inkScreen.title" type="text" autocomplete="off"
                   placeholder="给今天的你" />
          </div>
          <div class="message-field">
            <label for="content">想说的话 <small>{{ characterCount }} 字</small></label>
            <textarea id="content" v-model="inkScreen.text" rows="4"
                      placeholder="写一段想让对方看到的话…"></textarea>
          </div>
        </div>
      </div>

      <p v-if="error" class="problem" role="alert">{{ error }}</p>
      <div class="editor-footer">
        <div class="note">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 2 4 5v6c0 5 3 8 8 11 5-3 8-6 8-11V5Z"/>
            <path d="m8.5 11.5 2.5 2.6 4.8-5"/>
          </svg>
          <span>图文仅发送到本站生成预览，相框发布暂未开放。</span>
        </div>
        <button type="submit" class="next" aria-label="预览效果" :disabled="reading">
          预览效果
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h16m-6-6 6 6-6 6"/></svg>
        </button>
      </div>
    </form>

    <div id="wifi-card" :class="{ 'network-setup': configuring }">
      <Wifi v-slot="{ open }">
        <button type="button" class="network-link" aria-label="相框配网" aria-describedby="wifi-tip" @click="open">
          <span class="network-icon">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M2 8q10-9 20 0M5 12q7-6 14 0m-11 4q4-4 8 0"/>
              <circle cx="12" cy="19" r="1" fill="currentColor"/>
            </svg>
          </span>
          <span class="network-copy">
            <strong>相框配网</strong>
            <span id="wifi-tip">首次使用或更换 Wi-Fi 时设置，预览可跳过。</span>
          </span>
          <span class="network-action">
            连接网络
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 5 7 7-7 7"/></svg>
          </span>
        </button>
      </Wifi>
    </div>
  </div>
</template>

<style scoped>
.gift-editor, .gift-editor * { box-sizing: border-box; }
.gift-editor {
  width: 100%;
  min-width: 0;
  font: 15px/1.6 var(--sans);
}
.editor-sheet, .network-setup, .network-link {
  width: 100%;
  border-radius: 24px;
  background: #fff;
  border: 1px solid var(--line);
  box-shadow: var(--shadow);
}
.editor-sheet, .network-setup { padding: clamp(22px, 3.5vw, 36px); }
.composition {
  display: grid;
  grid-template-columns: minmax(0, 0.94fr) minmax(0, 1.06fr);
  gap: clamp(24px, 4vw, 44px);
}
.photo-field, .writing, .message-field {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.writing { gap: 22px; }
.message-field { flex: 1; }
h2, label, .network-copy strong {
  font: 700 18px/1.5 var(--serif);
  letter-spacing: .05em;
}
h2, label {
  display: flex;
  align-items: center;
  gap: 9px;
  margin-bottom: 10px;
}
small {
  color: var(--muted);
  font: 400 13px/1.5 var(--sans);
  letter-spacing: 0;
}
label small { margin-left: auto; font-variant-numeric: tabular-nums; }
button {
  font: inherit;
  color: inherit;
  cursor: pointer;
  background: none;
  border: 0;
  transition: background-color .18s, box-shadow .18s;
}
button:focus-visible {
  outline: 3px solid #22947d;
  outline-offset: 3px;
}
button:disabled { cursor: wait; }
svg {
  display: block;
  width: 20px;
  height: 20px;
  flex: none;
  stroke: currentColor;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-width: 1.8;
  fill: none;
}
.photo-area {
  flex: 1;
  display: grid;
  position: relative;
  border-radius: 17px;
  background: #f4fafb;
  min-height: 250px;
}
.choose-photo {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 100%;
  border-radius: inherit;
  border: 1.5px dashed #a5cbd1;
  background: linear-gradient(155deg, #f2fafc, #eff9f6);
  padding: 18px;
}
.choose-photo > * { pointer-events: none; }
.illustration {
  width: min(195px, 80%);
  height: auto;
  margin-bottom: 10px;
  transition: transform .25s ease;
}
.choose-photo strong, .network-action, .photo-actions button, .next, .note {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}
.choose-photo strong { font-size: 17px; color: var(--accent); }
.choose-photo strong svg { width: 17px; stroke-width: 2.2; }
.photo-hint { color: var(--muted); font-size: 13px; margin-top: 4px; }
.drag-hint { display: none; }
@media (hover: hover) and (pointer: fine) {
  .drag-hint { display: inline; }
}
.photo {
  width: 100%;
  height: 100%;
  position: absolute;
  object-fit: cover;
  border-radius: inherit;
}
.photo-actions {
  display: flex;
  position: absolute;
  bottom: 10px;
  right: 10px;
  gap: 8px;
}
.photo-actions button {
  background: #142f39d9;
  color: #fff;
  font-size: 14px;
  border-radius: 12px;
  min-height: 44px;
  padding: 0 14px;
}
.photo-actions svg { width: 16px; }
.dragging { outline: 3px solid var(--accent); outline-offset: 3px; }
.dragging > * { pointer-events: none; }
input[type="text"], textarea {
  width: 100%;
  display: block;
  border: 1px solid #cfdddd;
  border-radius: 13px;
  padding: 12px 16px;
  background: #fcfefd;
  font: 400 16px/1.65 var(--sans);
  color: var(--ink);
  transition: border-color .18s, box-shadow .18s;
}
textarea { flex: 1; resize: vertical; min-height: 134px; }
input::placeholder, textarea::placeholder { color: #75858c; }
input:focus, textarea:focus {
  border-color: #33987e;
  background: #fff;
  box-shadow: 0 0 0 3px #21987318;
}
.editor-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  border-top: 1px solid var(--line);
  padding-top: 22px;
  margin-top: 26px;
}
.note {
  font-size: 13px;
  gap: 8px;
  color: var(--muted);
}
.note svg { width: 17px; color: #4a9381; }
.problem { color: #ad433d; margin-top: 16px; font-size: 15px; }
.next {
  flex: none;
  gap: 14px;
  min-height: 50px;
  padding: 0 32px;
  color: white;
  border-radius: 14px;
  background: var(--accent);
  box-shadow: 0 5px 12px #11795f21;
  font: 700 17px/1.5 var(--serif);
}
.network-link {
  margin-top: 18px;
  padding: 19px clamp(22px, 3.5vw, 36px);
  display: flex;
  align-items: center;
  gap: 16px;
  text-align: left;
  border-radius: 20px;
}
.network-icon {
  flex: none;
  display: grid;
  place-items: center;
  width: 48px;
  height: 48px;
  border-radius: 16px;
  background: #e3f3ff;
  color: #2886c4;
}
.network-icon svg { width: 26px; height: 26px; }
.network-copy { display: grid; gap: 3px; }
.network-copy strong { font-size: 17px; }
#wifi-tip { color: var(--muted); font-size: 14px; }
.network-action { flex: none; margin-left: auto; color: var(--accent); font-weight: 600; }
.network-action svg { width: 16px; }
@media (hover: hover) {
  .next:hover { background: #0a684f; }
  .network-link:hover { background: #f7fcfb; }
  .choose-photo:hover { border-color: var(--accent); }
  .photo-actions button:hover { background: #142f39; }
}
@media (hover: hover) and (prefers-reduced-motion: no-preference) {
  .choose-photo:hover .illustration { transform: translateY(-3px) rotate(-3deg); }
}
@media (max-width: 700px) {
  .editor-sheet, .network-setup { padding: 18px; border-radius: 19px; }
  .composition { grid-template-columns: minmax(0, 1fr); gap: 18px; }
  .writing { gap: 16px; }
  h2, label { font-size: 16px; margin-bottom: 7px; }
  .photo-area { min-height: 174px; }
  .choose-photo { padding: 10px; }
  .illustration { width: 140px; margin-bottom: 4px; }
  .choose-photo strong { font-size: 16px; }
  .photo-hint { font-size: 12px; }
  input[type="text"], textarea { padding: 10px 12px; }
  textarea { min-height: 112px; }
  .editor-footer { margin-top: 18px; padding-top: 14px; flex-direction: column; gap: 12px; }
  .next { width: 100%; min-height: 46px; font-size: 16px; }
  .note { font-size: 12px; align-self: flex-start; }
  .network-link { margin-top: 14px; border-radius: 17px; padding: 15px; gap: 11px; }
  .network-icon { width: 38px; height: 38px; border-radius: 13px; }
  .network-action { gap: 2px; font-size: 14px; }
  .network-copy strong { font-size: 16px; }
  #wifi-tip { font-size: 12px; }
}
@media (max-width: 370px) {
  .network-icon { display: none; }
}
</style>
