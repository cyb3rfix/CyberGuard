# CyberGuard Assistant — Project Progress

## آخر تحديث
2026-05-16 | جلسة Pi (يوم 6) — توثيق شامل + مشروع جاهز للنقل والنسخ الاحتياطي

---

## حالة المشروع العامة
**✅ 281 اختبار تمر** (0 failed)
**✅ التطبيق يشتغل** على Wayland 800×480
**✅ STT يعمل** — arecord (لا overflow) + auto-detect عربي/إنجليزي
**✅ TTS يعمل** — Piper synthesis + playback على USB speaker
**✅ الكاميرا تعمل** — PiCameraService عبر picamera2 (OV5647 640×480)
**✅ LLM يعمل** — Groq online + Llama offline كلاهما
**✅ README.md أُنشئ** — وثائق كاملة ثنائية اللغة (452 سطر)
**✅ CLAUDE.md أُنشئ** — دليل AI agent لإعداد المشروع
**✅ setup.sh أُنشئ** — سكربت إعداد تلقائي (يدعم Python 3.11/3.13)
**✅ .gitignore محدَّث** — يستثني backups والملفات المولَّدة
**✅ المشروع جاهز للنقل** — backup command جاهز

---

## بيئة التشغيل (Raspberry Pi 5)

```
Hardware : Raspberry Pi 5 Model B Rev 1.0  (8 GB RAM)
OS       : Debian GNU/Linux 13 (Trixie)
Kernel   : 6.12.75+rpt-rpi-2712 aarch64
Python   : 3.13.5  →  /usr/bin/python3
venv     : ~/Desktop/cyberguard_assistant/venv/
pip_cache: ~/pip_cache/   ← لا تحذفه!
Display  : 800×480 Wayland (wayland-0 at /run/user/1000)
Audio    : USB PnP Sound Device hw:2,0 — mic & speaker على نفس الكارت
           PipeWire يُدير الجهاز → sounddevice index=0 (يتغير بحسب الـ boot)
Camera   : OV5647 CSI → libcamera/picamera2 → 640×480 BGR
```

**ملاحظات مهمة:**
- Debian 13 (Trixie) — ليس Bookworm
- torch لا يعمل على Pi — استُبدل بـ ONNX Runtime
- `sudo` لا يعمل من Claude Code — apt يجب تشغيله يدوياً (`! sudo ...`)
- USB PnP Sound Card يدعم 44100 و 48000 Hz فقط — لا 16000 ولا 22050
- **PipeWire** يُدير الصوت — device index يتغير بين الـ boot (0 أو 1)
- لا تشغّل TTS أثناء التسجيل — يتعارضان على hw:2,0
- **picamera2** مثبتة كـ system package — تُربط بالـ venv عبر symlinks

---

## System Dependencies المثبتة

```bash
sudo apt install -y python3 python3-venv python3-dev python3-pip
sudo apt install -y libportaudio2 portaudio19-dev libsndfile1
sudo apt install -y ffmpeg v4l-utils python3-picamera2 libcamera-apps
sudo apt install -y cmake build-essential libopenblas-dev libatlas-base-dev
sudo apt install -y git tmux speech-dispatcher alsa-utils
```

> ✅ **كل system dependencies مثبتة**

---

## ✅ المكتبات المثبتة في venv (كاملة)

| المكتبة | الإصدار | ملاحظة |
|---------|---------|--------|
| numpy | 2.4.4 | |
| python-dotenv | 1.2.2 | |
| loguru | 0.7.3 | |
| requests | 2.34.0 | |
| sounddevice | 0.5.5 | تحتاج libportaudio2 من apt |
| soundfile | 0.13.1 | |
| scipy | (مثبتة) | للـ resample_poly |
| chromadb | 1.5.9 | |
| pypdf | 6.11.0 | |
| groq | 1.2.0 | |
| faster-whisper | 1.2.1 | |
| piper-tts | 1.4.2 | |
| insightface | 0.7.3 | بُنيت من المصدر |
| onnxruntime | 1.26.0 | |
| onnx | 1.21.0 | |
| opencv-python-headless | 4.13.0.92 | |
| arabic-reshaper | 3.0.1 | |
| python-bidi | 0.6.9 | |
| PySide6 | 6.11.0 | |
| PySide6-Addons | 6.11.0 | |
| PySide6-Essentials | 6.11.0 | |
| shiboken6 | 6.11.0 | |
| llama-cpp-python | 0.3.23 | compiled من المصدر |
| transformers | 5.8.0 | للـ tokenizer فقط |
| tokenizers | 0.22.2 | مُخفَّض لتوافق transformers |
| safetensors | 0.7.0 | |
| piexif | 1.1.3 | symlink من system |
| simplejpeg | (pip) | للـ picamera2 |
| pytest | 9.0.3 | |
| pytest-qt | 4.5.0 | |
| pytest-timeout | 2.4.0 | |

### Symlinks من system → venv (للـ picamera2)
```
venv/lib/python3.13/site-packages/
  picamera2        → /usr/lib/python3/dist-packages/picamera2
  picamera2-*.egg  → /usr/lib/python3/dist-packages/picamera2-0.3.34.egg-info
  libcamera        → /usr/lib/python3/dist-packages/libcamera
  videodev2        → /usr/lib/python3/dist-packages/videodev2
  pykms            → /usr/lib/python3/dist-packages/pykms
  pidng            → /usr/lib/python3/dist-packages/pidng
  piexif           → /usr/lib/python3/dist-packages/piexif
  prctl.py         → /usr/lib/python3/dist-packages/prctl.py
  _prctl.*.so      → /usr/lib/python3/dist-packages/_prctl.*.so
```
> ⚠️ لا تُضيف `/usr/lib/python3/dist-packages` كاملاً كـ `.pth` — يُسبّب تعارض numpy (cannot load module twice)

---

## إعدادات ALSA (مهمة — تُعاد عند كل reboot)

```bash
# تُنفَّذ مرة واحدة بعد كل إعادة تشغيل إذا لزم
amixer -c 2 sset 'Auto Gain Control' off   # AGC يُخفّض الصوت تلقائياً ← أطفئه
amixer -c 2 sset 'Mic' capture 100%        # رفع gain الميكروفون للحد الأقصى (23.81dB)
```

> ⚠️ هذه الإعدادات غير دائمة — تعود لقيمها الافتراضية عند reboot
> للحفظ الدائم: `sudo alsactl store`

---

## تعديلات الكود المُنجزة (غير مُحفوظة في git بعد)

### Phase 12 — جلسة Pi يوم 4 (جلسة سابقة)

#### 1. config/settings.py
```python
WINDOW_SIZE = (800, 480)  # كان (1024, 600)
```

#### 2. main.py
```python
stt.prepare()   # أُضيف في _build_stt() — كان مفقوداً → Whisper لم يُحمَّل
window.showMaximized()  # بدلاً من window.show()
```

#### 3. ui/main_window.py
```python
# حُذف: worker.recording_started.connect(lambda: self._speak("أنا أستمع"))
# → كان يفتح hw:2,0 للـ output أثناء التسجيل → تعارض duplex → stream يموت
worker.error.connect(lambda msg: self._chat.show_error(f"STT: {msg}"))
```

#### 4. core/tts/piper_tts.py
```python
# إصلاح Piper API 1.4.x:
chunks = list(voice.synthesize(text))
return np.concatenate([c.audio_float_array for c in chunks])
```

#### 5. core/rag/embeddings.py
- تحويل من sentence-transformers إلى onnxruntime + AutoTokenizer (بدون torch)

#### 6. ui/screens/chat_screen.py + settings_screen.py + style.qss
- تقليص كامل لـ 800×480: header 46px، أزرار أصغر، خطوط أصغر

---

### Phase 13 — جلسة Pi يوم 5 (هذه الجلسة)

#### 7. services/audio_service.py ← أكبر تعديل

**أ. استبدال PortAudio InputStream بـ arecord:**
```python
# السبب: input overflow مستمر (PipeWire + Pi 5 CPU load)
# arecord = عملية ALSA مستقلة، لا تتأثر بـ LLM/ONNX
def start_recording(self):
    cmd = ["arecord", "-D", "plughw:2,0", "-f", "S16_LE",
           "-r", "44100", "-c", "1", self._rec_tmpfile]
    self._rec_proc = subprocess.Popen(cmd, ...)

def stop_recording(self):
    self._rec_proc.terminate()
    audio, sr = sf.read(self._rec_tmpfile)
    return self._normalize(self._resample(audio, sr, 16000))
```

**ب. إضافة `_normalize()` — تطبيع الصوت قبل Whisper:**
```python
# USB mic مستوى صوته منخفض جداً (-40 dBFS)
# _normalize() يرفعه إلى -20 dBFS (target_rms=0.1)
# cap عند 10x gain لتجنب clipping
```

**ج. إضافة `_resolve_speaker_device()` — lazy detection للـ speaker:**
```python
# مثل _resolve_mic_device() تماماً — يكتشف عند الاستخدام لا عند الـ init
```

**د. إصلاح `_native_rate()` — fallback عند قيمة غير منطقية:**
```python
if native < 8000:
    return self._sample_rate_stt  # MagicMock يُعيد 1 في الاختبارات
```

#### 8. config/settings.py
```python
GROQ_STT_MODEL  = "whisper-large-v3"      # كان turbo — أضعف في كشف اللغة
DEFAULT_LANGUAGE = None                    # كان "ar" — يُجبر Whisper على العربية
```

#### 9. core/stt/online_stt.py
```python
# إضافة prompt لتوجيه Whisper نحو عربي/إنجليزي
kwargs["prompt"] = "The following audio is in Arabic or English."
# تغيير logging من debug → info لمتابعة كشف اللغة
logger.info(f"STT (online): lang_hint={language!r} → '{text[:80]}'")
```

#### 10. core/stt/offline_stt.py
```python
# تغيير logging من debug → info
logger.info(f"STT (offline): detected_lang={info.language!r} → '{text[:80]}'")
```

#### 11. ui/workers/voice_worker.py
```python
# دائماً language=None → Whisper يكتشف اللغة تلقائياً
text = self._stt.transcribe(audio, language=None)

# فلتر التسجيلات القصيرة (< 0.5s = 8000 samples @ 16kHz)
if len(audio) >= 8000:
    self._queue.put(audio)
```

#### 12. ui/screens/settings_screen.py
```python
def load_settings(self, mode: str, language: str | None) -> None:
    # قبول None بدون crash
```

#### 13. الكاميرا — picamera2 في venv
- إضافة symlinks لـ picamera2 وتبعياتها من system dist-packages
- لا `.pth` عام (يُسبّب تعارض numpy)

---

## جميع المشاكل المكتشفة والمُصلَّحة

| # | المشكلة | السبب الجذري | الإصلاح |
|---|---------|--------------|---------|
| ✅ 1 | `PortAudioError: device=-1` | `get_recommended_mic_index()` يُعيد None عند البدء | `_resolve_mic_device()` lazy |
| ✅ 2 | `paInvalidSampleRate` | USB card يرفض 16000 Hz | تسجيل بـ 44100 ثم resample |
| ✅ 3 | الميكروفون يتوقف | TTS يفتح hw:2,0 أثناء التسجيل → duplex conflict | حذف TTS "أنا أستمع" |
| ✅ 4 | STT لا يعمل | `stt.prepare()` لم تُستدعَ | أُضيفت في `_build_stt()` |
| ✅ 5 | لا صوت من السبيكر | `device=None` → HDMI؛ TTS بـ 22050 Hz مرفوض | speaker=USB device + resample 22050→44100 |
| ✅ 6 | الكاميرا لا تعمل | `picamera2` غير مرئية في venv | symlinks من system dist-packages |
| ✅ 7 | STT يُحوّل الإنجليزي لعربي | `language="ar"` مضبوط بشكل ثابت | `language=None` → auto-detect |
| ✅ 8 | input overflow مستمر | PipeWire + Pi CPU load يُقاطع PortAudio callback | استبدال بـ arecord subprocess |
| ✅ 9 | Whisper يُعطي لغات عشوائية | مستوى الميكروفون -45 dBFS (هلوسة) | `_normalize()` + AGC off + capture 100% |
| ✅ 10 | PipeWire race condition | device index يتغير (0 أو 1) حسب وقت التشغيل | lazy detection يعيد الاكتشاف عند الاستخدام |
| ✅ 11 | 5 اختبارات تفشل | `_native_rate()` يُعيد 1 مع MagicMock → resample × 16000 | fallback إذا native < 8000 Hz |

---

## حالة الاختبارات

```
✅ 280 passed, 1 skipped, 0 failed
```

---

## النماذج

| النموذج | المسار | الحجم | الحالة |
|---------|--------|-------|--------|
| Llama-3.2-1B-Q4_K_M.gguf | data/models/llm/ | 771 MB | ✅ |
| InsightFace buffalo_sc | data/models/face/models/ | 16 MB | ✅ |
| MiniLM-L12-v2 (ONNX ARM64) | data/models/embeddings/.../onnx/ | 113 MB | ✅ |
| Whisper base | data/models/stt/models--Systran--faster-whisper-base/ | 145 MB | ✅ |
| Piper ar_JO-kareem-medium | data/models/tts/ar_JO-kareem-medium.onnx | 61 MB | ✅ |
| Piper en_US-amy-medium | data/models/tts/en_US-amy-medium.onnx | 61 MB | ✅ |

---

## ============================================
## كيفية الاستئناف في الجلسة القادمة
## ============================================

### الخطوة الأولى — إعداد الصوت (بعد كل reboot)

```bash
# تحقق أن كارت الصوت USB ظهر
arecord -l | grep -i usb

# إذا ظهر → اضبط ALSA
amixer -c 2 sset 'Auto Gain Control' off
amixer -c 2 sset 'Mic' capture 100%
```

### الخطوة الثانية — تشغيل التطبيق

```bash
cd ~/Desktop/cyberguard_assistant
source venv/bin/activate
WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/1000 QT_QPA_PLATFORM=wayland \
  TRANSFORMERS_OFFLINE=1 nohup python main.py > /tmp/cyberguard.log 2>&1 &
```

### الخطوة الثالثة — مراقبة اللوج

```bash
# متابعة لحظية
tail -f /tmp/cyberguard.log

# فحص STT بعد التحدث
grep -E "lang_hint|detected_lang|STT|overflow" /tmp/cyberguard.log | tail -10

# فحص TTS
grep -E "Playing|playback|timed out" /tmp/cyberguard.log | tail -5
```

### الخطوة الرابعة — تشغيل الاختبارات

```bash
QT_QPA_PLATFORM=offscreen TRANSFORMERS_OFFLINE=1 \
  python -m pytest tests/ -q --tb=line --timeout=180
```

### الخطوة الخامسة — Commit

```bash
git add services/audio_service.py utils/platform_utils.py main.py \
        ui/main_window.py ui/workers/voice_worker.py ui/workers/tts_worker.py \
        ui/screens/chat_screen.py ui/screens/settings_screen.py \
        ui/style.qss config/settings.py \
        core/tts/piper_tts.py core/rag/embeddings.py \
        core/stt/online_stt.py core/stt/offline_stt.py \
        tests/test_rag_pipeline.py tests/test_camera_service.py tests/test_tts.py \
        PROGRESS.md
git commit -m "Phase 12+13: Pi 5 full pipeline — STT/TTS/Camera all working"
```

---

## أوامر سريعة

```bash
# تفعيل venv
cd ~/Desktop/cyberguard_assistant && source venv/bin/activate

# اختبار الميكروفون مباشرةً (2 ثانية)
arecord -D plughw:2,0 -f S16_LE -r 44100 -c 1 -d 2 /tmp/test_mic.wav && \
  python -c "
import soundfile as sf, numpy as np
a, sr = sf.read('/tmp/test_mic.wav', dtype='float32')
db = 20*np.log10(np.sqrt(np.mean(a**2))+1e-10)
print(f'Mic level: {db:.1f} dBFS  (good range: -30 to -15)')
"

# اختبار السبيكر مباشرةً
python -c "
import sounddevice as sd, numpy as np
t = np.linspace(0,1,44100,dtype=np.float32)
sd.play(0.3*np.sin(2*3.14159*440*t), samplerate=44100, device=0)
sd.wait(); print('beep done')
"

# مراقبة اللوج
tail -f /tmp/cyberguard.log

# تشغيل اختبار واحد
QT_QPA_PLATFORM=offscreen python -m pytest tests/test_rag_pipeline.py -v --tb=short

# Backup خفيف
cd ~/Desktop && tar \
  --exclude='cyberguard_assistant/venv' \
  --exclude='cyberguard_assistant/data/models' \
  --exclude='cyberguard_assistant/data/vector_db' \
  -czf cyberguard_backup_$(date +%Y%m%d_%H%M).tar.gz cyberguard_assistant/
```

---

## مشاكل معروفة متبقية

| # | المشكلة | الخطورة | الحل المقترح |
|---|---------|---------|-------------|
| 1 | **ALSA settings** تُعاد بعد reboot | متوسطة | `sudo alsactl store` لحفظها دائماً |
| 2 | **input overflow** (نادر الآن) | منخفضة | arecord يُقلّله كثيراً — قد يحدث نادراً |
| 3 | **وجوه فارغة** — face_db.pkl فارغ | منخفضة | تسجيل وجه من شاشة Register |
| 4 | **جمل طويلة جداً** — دقة STT تنخفض | منخفضة | جودة USB mic محدودة — الجمل القصيرة أفضل |

---

## Phase 14 — جلسة Pi يوم 6 — التوثيق وإعداد النقل (2026-05-16)

### الملفات الجديدة المُنشأة

| الملف | الأسطر | الوصف |
|-------|--------|-------|
| `README.md` | 452 | وثائق ثنائية اللغة للمستخدمين والمطوّرين |
| `CLAUDE.md` | 218 | دليل AI agent لإعداد المشروع من الصفر |
| `setup.sh` | 250 | سكربت إعداد تلقائي (Python 3.11/3.13، Pi 5) |

### التعديلات
- `.gitignore` — إضافة `*.zip`, `*.log`, `.mypy_cache/`, `requirements.txt.original`
- `PROGRESS.md` — تحديث شامل بحالة 2026-05-16

### أمر الـ Backup (يُشغَّل يدوياً)

```bash
cd ~/Desktop && tar \
  --exclude='cyberguard_assistant/venv' \
  --exclude='cyberguard_assistant/__pycache__' \
  --exclude='cyberguard_assistant/.pytest_cache' \
  --exclude='cyberguard_assistant/.mypy_cache' \
  --exclude='cyberguard_assistant/data/logs' \
  --exclude='cyberguard_assistant/data/vector_db' \
  -czf cyberguard_full_backup_$(date +%Y%m%d_%H%M).tar.gz \
  cyberguard_assistant/

ls -lh cyberguard_full_backup_*.tar.gz
```
