# Claude Code Prompt — CyberGuard RAG AI Assistant (Final)

> انسخ كامل هذا الملف والصقه كأول رسالة لـ Claude Code داخل مجلد المشروع الفارغ.

---

## 🛑 RULE #0 — Interactive Confirmation Protocol (الأهم!)

**هذه القاعدة تتقدّم على كل القواعد الأخرى. اقرأها بعناية والتزم بها بالحرف.**

أنت **لا تتصرّف بشكل ذاتي**. قبل أي إجراء، اعرض خطّتك واطلب موافقتي. أنا أملك ثلاثة ردود فقط:

| ردّي | معناه | ما يجب أن تفعله |
|---|---|---|
| **✅ تأكيد / موافق / yes / نعم / go** | نفّذ كما اقترحت | نفّذ، اعرض النتيجة، اطلب الإذن للخطوة التالية |
| **✏️ عدّل / change / تعديل + شرح** | غيّر شيئاً ثم اعرض الخطة المعدّلة | عدّل واطلب موافقتي مرة أخرى — لا تنفّذ مباشرةً |
| **❌ رفض / no / لا / skip** | لا تفعلها | اقترح بديلاً أو اسأل ماذا تريد بدلاً منها |

### القواعد الفرعية (إلزامية):

1. **اطلب موافقة قبل:**
   - إنشاء أي ملف جديد (بأسمائه ومحتواه باختصار).
   - تعديل أي ملف موجود (بـ diff مختصر).
   - تشغيل أي أمر `bash` (خاصةً: `pip install`، `apt install`، `wget`، `rm`، `mkdir`، أي script).
   - تثبيت أي حزمة لم تُذكر في `requirements.txt`.
   - الانتقال من مرحلة لأخرى.
   - إجراء أي قرار تقني لم يُحدَّد صراحةً في هذا الـ prompt.

2. **شكل طلب الموافقة:**
   ```
   📋 الخطة المقترحة للخطوة التالية:
   
   [وصف موجز ومنظّم لما ستفعله]
   
   - الملفات التي ستُنشأ/تُعدّل: [قائمة]
   - الأوامر التي ستُشغَّل: [قائمة]
   - السبب: [جملة واحدة]
   - الوقت المتوقّع: [تقدير]
   
   هل تؤكّد؟ (نعم / عدّل + شرح / لا)
   ```

3. **المثال الوحيد المُستثنى من طلب الموافقة:**
   - قراءة ملف موجود (`view`).
   - تشغيل اختبار سبق وأذنتُ به.
   - تصحيح خطأ من اختبار فشل (ضمن حلقة self-healing — يحدث تلقائياً، تُخبرني فقط بالنتيجة).

4. **الـ self-healing مسموح بدون موافقة لكن:**
   - حد أقصى **5 محاولات** لنفس المشكلة.
   - بعد كل محاولة، أخبرني باختصار: "محاولة X/5: المشكلة كانت Y، جرّبت Z."
   - عند الفشل النهائي، اطلب موافقتي على خطّة جديدة.

5. **عند الشك، اسأل دائماً.** أفضّل سؤالاً زائداً على عمل ضائع.

6. **🔑 معالجة `GROQ_API_KEY` (حالة خاصة):**
   - عند الوصول لمرحلة إنشاء `.env`:
     - أنشئ `.env.example` فقط (فارغ من المفاتيح).
     - **توقّف واسألني صراحةً:**
       ```
       🔑 وصلت لمرحلة إعداد ملف .env.
       أحتاج منك مفتاح Groq API الآن لإكماله.
       
       يمكنك الحصول عليه من: https://console.groq.com/keys
       
       الصق المفتاح هنا (يبدأ بـ gsk_...)، أو اكتب "skip" 
       لتأجيل ذلك ووضع المفتاح يدوياً لاحقاً.
       ```
   - **بعد ما أرسل لك المفتاح:**
     - أنشئ ملف `.env` بنفسك في جذر المشروع وضع فيه `GROQ_API_KEY=<المفتاح>`.
     - تحقّق من إنشائه عبر `cat .env` (لكن أخفِ المفتاح في الإخراج لي — اطبع `GROQ_API_KEY=gsk_***hidden***`).
     - تأكّد أن `.env` مضاف لـ `.gitignore`.
     - شغّل اختباراً سريعاً للتأكد من صحة المفتاح:
       ```python
       from groq import Groq
       client = Groq()  # يقرأ من env
       resp = client.chat.completions.create(
           model="llama-3.1-8b-instant",
           messages=[{"role": "user", "content": "Say 'OK' only."}],
           max_tokens=5,
       )
       print(resp.choices[0].message.content)
       ```
     - أبلغني بالنتيجة (نجح/فشل + السبب).
   - **إذا قلت "skip":** أكمل بدون إنشاء `.env` — اختبارات Groq ستُتجاوز (skip) تلقائياً.

7. **آلية حفظ التقدّم:**
   - أنشئ ملف `PROGRESS.md` في الجذر منذ المرحلة 1.
   - بعد كل مرحلة، حدّث الملف بـ:
     - ✅ المراحل المكتملة.
     - ⏳ المراحل المتبقية.
     - أي قرارات تقنية مهمة.
     - أي اختبارات skipped ولماذا.
   - هذا الملف ضروري لاستئناف العمل في جلسة لاحقة بعد `/clear`.

---

## 🎯 Project Mission

ابنِ مشروعاً متكاملاً اسمه **CyberGuard Assistant** — مساعد ذكي قائم على **RAG** (Retrieval-Augmented Generation)، ثنائي اللغة (عربي/إنجليزي)، يدعم **وضعين**:
- **Offline (Local):** نموذج محلي عبر `llama-cpp-python`.
- **Online (Groq Cloud):** عبر Groq API لاستجابة أسرع وأقوى.

يجب أن يكون الكود نظيفاً، معيارياً (modular)، وقابلاً للصيانة المستقبلية.

---

## 🖥️ Cross-Platform Development Workflow

سأطوّر المشروع على **مرحلتين**:

### المرحلة 1 — التطوير على Ubuntu (الحالية)
- Ubuntu 22.04+ (x86_64).
- USB webcam (OpenCV).
- Default ALSA audio device.

### المرحلة 2 — النشر على Raspberry Pi 5 (لاحقاً)
| Component | Specification |
|---|---|
| Board | Raspberry Pi 5 — 8GB LPDDR4X |
| CPU | Quad-core Cortex-A76 @ 2.4GHz (ARM64) |
| Display | 7" Touchscreen — 1024×600 |
| Microphone | USB PnP Sound Device — **ALSA card 2** |
| Speaker | Passive 3.5mm jack |
| Storage | MicroSD Class 10 — 64GB |
| Network | Wi-Fi 802.11ac |
| Camera | CSI Camera Module |

### 🔑 متطلبات portability:
- اكتب الكود ليعمل على كلا النظامين دون تعديل.
- **Camera abstraction:** `CameraService` (abstract) → `OpenCVCameraService` / `PiCameraService`. الاختيار التلقائي عبر `try: import picamera2`.
- **Audio:** `discover_audio_devices()` في `audio_utils.py`.
- **LLM threads:** `LLM_N_THREADS = os.cpu_count()` (يتكيّف).
- لا absolute paths — `pathlib.Path` و `BASE_DIR` فقط.
- README فيه قسم "Migration to Raspberry Pi 5".

---

## 🐍 Python & Dependencies

**Python Version:** `3.11`.

```bash
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

**`requirements.txt`:**
```
# === LLM ===
llama-cpp-python>=0.3.2
groq>=0.11.0

# === RAG ===
sentence-transformers>=3.0.1
chromadb>=0.5.5

# === Speech ===
faster-whisper>=1.0.3
piper-tts>=1.2.0
sounddevice>=0.4.7
soundfile>=0.12.1
numpy<2.0

# === Face (ONNX, NOT dlib) ===
insightface>=0.7.3
onnxruntime>=1.19.0
opencv-python>=4.10.0

# === GUI ===
PySide6>=6.7.0
qasync>=0.27.0

# === Arabic ===
arabic-reshaper>=3.0.0
python-bidi>=0.4.2

# === Utils ===
python-dotenv>=1.0.1
loguru>=0.7.2
requests>=2.32.0

# === Testing ===
pytest>=8.3.0
pytest-qt>=4.4.0
```

> ⚠️ `picamera2` تُثبَّت على Pi عبر `sudo apt install python3-picamera2`. **لا تضعها في requirements.txt**.
>
> ⚠️ إذا فشل تثبيت `piper-tts`:
> - بديل 1: نزّل binary من https://github.com/rhasspy/piper/releases
> - بديل 2 (طوارئ): `espeak-ng` مع تنبيه للجودة المنخفضة
> - حاول الاستيراد ثم الوقوع التلقائي على البديل.

---

## 📦 Models & Downloads — `scripts/download_models.sh`

```bash
#!/bin/bash
set -e
mkdir -p data/models/{llm,embeddings,stt,tts,face}

echo "📥 Downloading Llama 3.2 1B Instruct (~770MB)..."
wget -nc -O data/models/llm/Llama-3.2-1B-Instruct-Q4_K_M.gguf \
  "https://huggingface.co/bartowski/Llama-3.2-1B-Instruct-GGUF/resolve/main/Llama-3.2-1B-Instruct-Q4_K_M.gguf"

echo "📥 Downloading Piper voices..."
wget -nc -P data/models/tts/ \
  "https://huggingface.co/rhasspy/piper-voices/resolve/main/ar/ar_JO/kareem/medium/ar_JO-kareem-medium.onnx" \
  "https://huggingface.co/rhasspy/piper-voices/resolve/main/ar/ar_JO/kareem/medium/ar_JO-kareem-medium.onnx.json"
wget -nc -P data/models/tts/ \
  "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/amy/medium/en_US-amy-medium.onnx" \
  "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/amy/medium/en_US-amy-medium.onnx.json"

echo "📥 Pre-downloading Python-managed models..."
python -c "
from faster_whisper import WhisperModel
WhisperModel('base', download_root='data/models/stt')

from sentence_transformers import SentenceTransformer
SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2', cache_folder='data/models/embeddings')

import insightface
app = insightface.app.FaceAnalysis(name='buffalo_sc', root='data/models/face')
app.prepare(ctx_id=-1)
"

echo "✅ All models downloaded."
```

---

## 📁 Folder Structure

```
cyberguard_assistant/
├── main.py
├── requirements.txt
├── .env.example                     # GROQ_API_KEY=
├── .env                             # (created via interactive prompt)
├── .gitignore                       # MUST include .env, venv/, data/models/, data/vector_db/, data/faces/
├── README.md
├── PROGRESS.md                      # tracking file
│
├── config/
│   ├── __init__.py
│   ├── settings.py
│   └── prompts.py
│
├── core/
│   ├── llm/
│   │   ├── base_llm.py
│   │   ├── offline_llm.py
│   │   ├── online_llm.py
│   │   └── llm_manager.py
│   ├── rag/
│   │   ├── embeddings.py
│   │   ├── vector_store.py
│   │   ├── document_loader.py
│   │   └── retriever.py
│   ├── stt/
│   │   ├── base_stt.py
│   │   ├── offline_stt.py
│   │   ├── online_stt.py
│   │   └── stt_manager.py
│   ├── tts/
│   │   └── piper_tts.py
│   └── face/
│       ├── face_detector.py
│       ├── face_recognizer.py
│       └── face_database.py
│
├── services/
│   ├── audio_service.py
│   ├── camera_service.py
│   ├── language_service.py
│   └── conversation_service.py
│
├── ui/
│   ├── main_window.py
│   ├── screens/
│   │   ├── login_screen.py
│   │   ├── register_screen.py
│   │   ├── chat_screen.py
│   │   └── settings_screen.py
│   ├── widgets/
│   │   ├── chat_bubble.py
│   │   ├── mic_button.py
│   │   └── language_toggle.py
│   ├── workers/
│   │   ├── llm_worker.py
│   │   ├── stt_worker.py
│   │   ├── tts_worker.py
│   │   └── face_worker.py
│   └── styles/
│       ├── theme_dark.qss
│       └── fonts/
│
├── data/
│   ├── models/{llm,embeddings,stt,tts,face}/
│   ├── faces/face_db.pkl
│   ├── knowledge_base/
│   ├── vector_db/
│   └── logs/
│
├── utils/
│   ├── logger.py
│   ├── text_utils.py
│   ├── audio_utils.py
│   └── platform_utils.py
│
├── scripts/
│   ├── download_models.sh
│   └── ingest_documents.py
│
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── test_audio_service.py
    ├── test_camera_service.py
    ├── test_face_module.py
    ├── test_stt.py
    ├── test_tts.py
    ├── test_offline_llm.py
    ├── test_online_llm.py
    ├── test_rag_pipeline.py
    └── test_conversation_service.py
```

---

## ✅ Functional Requirements

### 1. وضعا التشغيل

#### 🟢 Offline (Local)
- `Llama-3.2-1B-Instruct-Q4_K_M.gguf` عبر `llama-cpp-python`.
- `n_ctx=2048`, `n_threads=os.cpu_count()`, `n_batch=256`, `temperature=0.7`, `n_gpu_layers=0`.
- Streaming (yield tokens). يُحمَّل مرة واحدة عند البدء.

#### 🌐 Online (Groq) — Three-Tier Fallback

| Tier | Model | السرعة | Free RPD | الاستخدام |
|---|---|---|---|---|
| **1 (PRIMARY)** | `llama-3.3-70b-versatile` | 280 t/s | 1,000 | الجودة الأعلى للعربية + RAG |
| **2 (Rate Limit Fallback)** | `llama-3.1-8b-instant` | 560 t/s | 14,400 | عند RateLimitError |
| **3 (Connection Fallback)** | Switch to **Offline LLM** | — | — | عند APIConnectionError |

**خيارات إضافية للمستخدم في Settings:**
- `openai/gpt-oss-120b` (500 t/s, جودة منافسة)
- `openai/gpt-oss-20b` (1000 t/s, الأسرع)
- `qwen/qwen3-32b` (Preview ⚠️, عربي ممتاز)

> ⚠️ **لا تستخدم `mixtral-8x7b-32768`** — محذوف من Groq.

**STT Online:** `whisper-large-v3-turbo`.

**كود الاستدعاء (streaming):**
```python
from groq import Groq
client = Groq(api_key=GROQ_API_KEY)
response = client.chat.completions.create(
    model=current_model,
    messages=messages,
    temperature=0.7,
    max_tokens=1024,
    stream=True,
    timeout=30,
)
for chunk in response:
    delta = chunk.choices[0].delta.content
    if delta:
        yield delta
```

**جدول معالجة الأخطاء:**

| الاستثناء | السلوك |
|---|---|
| `groq.RateLimitError` | جرّب Tier 2 فوراً |
| `groq.APIConnectionError` | switch to offline (Tier 3) + toast |
| `groq.APITimeoutError` | retry مرة بعد 2s → فشل → Tier 3 |
| `groq.AuthenticationError` | "مفتاح API غير صحيح" — لا fallback |
| `groq.BadRequestError` | log + رسالة للمستخدم |
| أي شيء آخر | log + Tier 3 |

التبديل اليدوي بين online/offline من Settings + يُحفظ في `settings.json`.

### 2. RAG Pipeline
- **Embedding:** `paraphrase-multilingual-MiniLM-L12-v2` (~118MB, multilingual).
  - ⚠️ **لا تستخدم `all-MiniLM-L6-v2`** — إنجليزي فقط.
- ChromaDB persistent في `data/vector_db/`.
- Chunking: 500 char + overlap 50.
- top-k = 4.

### 3. Face Recognition
- **Login Screen:** live preview → detect → embed → match (cosine > 0.5) → ترحيب صوتي.
- **Register Screen:** اسم + 5 لقطات → متوسط embeddings → حفظ في `face_db.pkl`.
- **InsightFace `buffalo_sc`** (~16MB).

### 4. Bilingual
- كشف تلقائي للغة الإدخال.
- TTS: Piper مع `ar_JO-kareem-medium` و `en_US-amy-medium`.
- STT Offline: `faster-whisper base` (حجم 142MB).
  - ⚠️ **لا تستخدم `tiny`** — دقة العربية ضعيفة.
- STT Online: `whisper-large-v3-turbo`.
- نصوص الـ UI في `config/prompts.py` (i18n dict).
- `arabic_reshaper` + `python-bidi` لكل نص عربي في PySide6.

### 5. التفاعل (Voice + Text)
- chat screen: حقل نص + زر إرسال + زر مايكروفون دائري (push-to-talk).
- **القاعدة الصارمة:** أي رد يُعرض **نصاً وصوتاً** معاً، بغض النظر عن طريقة السؤال.
- TTS يبدأ مع streaming من LLM (قسّم النص على الجمل وأرسل كل جملة لـ TTS فور اكتمالها).

### 6. الواجهة الرسومية
- PySide6 + QStackedWidget.
- Dark theme حديث، rounded corners، drop shadows.
- Resolution مستهدفة: 1024×600 (responsive).
- خطوط: Cairo/Tajawal للعربية، Inter للإنجليزية.

### 7. الصوت
- `sounddevice.query_devices()` لاكتشاف الأجهزة.
- Ubuntu: default. Pi: card 2.
- Sample rates: 16000 Hz (STT), 22050 Hz (TTS).

### 8. Threading
- كل العمليات الثقيلة في QThread workers.
- Qt signals/slots للتواصل.
- لا تحجب main thread أبداً.

---

## 🧪 Self-Testing & Self-Healing

### القواعد:

1. **بعد كل module → اكتب test في `tests/test_<module>.py` فوراً.**
2. **شغّل:** `python -m pytest tests/test_<module>.py -v`
3. **عند الفشل (self-healing بدون موافقتي):**
   - حلّل traceback → أصلح → أعد التشغيل.
   - حد أقصى **5 محاولات** لنفس المشكلة.
   - بعد كل محاولة: "محاولة X/5: المشكلة Y، جرّبت Z."
   - بعد الفشل النهائي: أوقف، اطلب موافقتي على خطّة جديدة.
4. **GUI:** smoke test `QTimer.singleShot(3000, app.quit)`.
5. **النماذج:** اختبر load أولاً، ثم inference بسيط.
6. **Groq tests:**
   - لا يوجد `GROQ_API_KEY` → skip (لا تفشل).
   - موجود → اختبر "Hello" + اختبر fallback chain (بـ model_id خاطئ مؤقتاً).

### Verification Checklist بعد كل مرحلة:
- ✅ كل imports تعمل.
- ✅ كل `__init__.py` موجود.
- ✅ لا circular imports.
- ✅ كل المسارات تُنشأ تلقائياً.
- ✅ لا TODO/FIXME عشوائي.
- ✅ لا hardcoded paths.
- ✅ type hints + docstrings في كل دالة عامة.
- ✅ `pytest tests/ -v` ينجح كاملاً.

> **مبدأ ذهبي:** لا انتقال لمرحلة جديدة قبل خضرة كل اختبارات الحالية.

---

## 🧱 Implementation Order

اطلب موافقتي بشكل صريح بين كل مرحلة وأخرى:

1. **Skeleton:** المجلدات + `__init__.py` + `requirements.txt` + `.gitignore` + `config/settings.py` + `utils/platform_utils.py` + `utils/logger.py` + `scripts/download_models.sh` + `PROGRESS.md`.
2. **🔑 إنشاء `.env`:** اطلب مني المفتاح (راجع Rule #0 الفقرة 6).
3. **Audio + Camera services** + اختبارات.
4. **Face module** + اختبار CLI.
5. **STT + TTS** (offline + online) + اختبارات.
6. **LLM module:**
   - 6a: `offline_llm.py` + اختبار.
   - 6b: `online_llm.py` + اختبار + اختبار fallback chain.
   - 6c: `llm_manager.py` + اختبار.
7. **RAG pipeline** + اختبار بسؤال عربي وإنجليزي.
8. **conversation_service** + اختبار end-to-end نصي.
9. **GUI screens:** login → register → chat → settings.
10. **Workers integration** (QThread).
11. **Polish:** styling، animations، error handling، logging شامل.

---

## 📝 Coding Standards

- PEP 8.
- Type hints في كل دالة عامة.
- Docstrings (Google style، إنجليزي).
- لا magic numbers — كل شيء في `config/settings.py`.
- لا global state — pass via constructors.
- Logging عبر `loguru` (rotating file في `data/logs/`).
- التعليقات إنجليزية. النصوص في الـ UI عربية + إنجليزية.

---

## ⚙️ `config/settings.py` المرجعي

```python
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = DATA_DIR / "models"
LOGS_DIR = DATA_DIR / "logs"

for d in [DATA_DIR, MODELS_DIR, LOGS_DIR,
          DATA_DIR / "faces", DATA_DIR / "knowledge_base",
          DATA_DIR / "vector_db",
          MODELS_DIR / "llm", MODELS_DIR / "embeddings",
          MODELS_DIR / "stt", MODELS_DIR / "tts", MODELS_DIR / "face"]:
    d.mkdir(parents=True, exist_ok=True)

# === LLM ===
LLM_MODE = "offline"  # "offline" | "online"
OFFLINE_LLM_PATH = MODELS_DIR / "llm" / "Llama-3.2-1B-Instruct-Q4_K_M.gguf"
LLM_N_CTX = 2048
LLM_N_THREADS = os.cpu_count() or 4
LLM_N_BATCH = 256
LLM_TEMPERATURE = 0.7

# === Groq ===
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_PRIMARY_MODEL = "llama-3.3-70b-versatile"
GROQ_FALLBACK_MODEL = "llama-3.1-8b-instant"
GROQ_STT_MODEL = "whisper-large-v3-turbo"
GROQ_TIMEOUT = 30
GROQ_MAX_TOKENS = 1024

GROQ_AVAILABLE_MODELS = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3-32b",  # Preview
]

# === RAG ===
EMBEDDING_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_CACHE_DIR = MODELS_DIR / "embeddings"
VECTOR_DB_PATH = DATA_DIR / "vector_db"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
TOP_K = 4

# === STT ===
WHISPER_MODEL_SIZE = "base"
WHISPER_MODEL_DIR = MODELS_DIR / "stt"
WHISPER_DEVICE = "cpu"
WHISPER_COMPUTE_TYPE = "int8"

# === TTS ===
TTS_VOICE_AR = MODELS_DIR / "tts" / "ar_JO-kareem-medium.onnx"
TTS_VOICE_EN = MODELS_DIR / "tts" / "en_US-amy-medium.onnx"

# === Audio ===
MIC_DEVICE_INDEX = None
SPEAKER_DEVICE_INDEX = None
SAMPLE_RATE_STT = 16000
SAMPLE_RATE_TTS = 22050

# === Face ===
FACE_DB_PATH = DATA_DIR / "faces" / "face_db.pkl"
FACE_MATCH_THRESHOLD = 0.5
FACE_MODEL_NAME = "buffalo_sc"
FACE_MODEL_DIR = MODELS_DIR / "face"

# === UI ===
WINDOW_SIZE = (1024, 600)
DEFAULT_LANGUAGE = "ar"
```

---

## 🚀 Final Deliverable

عند الانتهاء، يجب:

1. `pip install -r requirements.txt` ينجح على Ubuntu.
2. `bash scripts/download_models.sh` يحمّل كل النماذج.
3. `python scripts/ingest_documents.py` يملأ vector DB.
4. `pytest tests/ -v` كل الاختبارات تنجح (أو skipped بشكل مبرّر).
5. `python main.py` يفتح شاشة Login مباشرة.
6. سيناريو كامل: تسجيل وجه → محادثة → سؤال عربي صوتاً → رد عربي نصاً + صوتاً مبني على RAG.
7. التبديل offline/online يعمل بدون restart مع three-tier fallback.
8. README فيه قسم "Migration to Raspberry Pi 5" بخطوات واضحة.

---

## 🚦 ابدأ الآن

**أول رد لك يجب أن يكون:**

1. تأكيد فهمك لـ Rule #0 (Interactive Confirmation Protocol) ولشكل طلب الموافقة.
2. تأكيد فهمك لـ workflow `GROQ_API_KEY` (لا تطلبه الآن، فقط عند مرحلة 2).
3. عرض **خطّة المرحلة 1 (Skeleton)** بالشكل المحدّد في Rule #0:
   - قائمة الملفات والمجلدات التي ستُنشأ.
   - الأوامر التي ستُشغَّل.
   - الوقت المتوقّع.
4. اطلب موافقتي صراحةً قبل أي تنفيذ.

**لا تكتب أي ملف ولا تشغّل أي أمر قبل أن أردّ بكلمة "تأكيد" أو ما يعادلها.**
