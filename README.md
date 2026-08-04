# 🛡️ CyberGuard Assistant

> **مساعد ذكي متخصّص في الأمن السيبراني، يعمل بالكامل على Raspberry Pi 5**
> **An AI-powered, bilingual (Arabic/English) cybersecurity assistant kiosk that runs fully on a Raspberry Pi 5.**

![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.13-blue)
![Platform](https://img.shields.io/badge/Platform-Raspberry%20Pi%205-red)
![Framework](https://img.shields.io/badge/GUI-PySide6-41cd52)
![License](https://img.shields.io/badge/License-MIT-green)
![Language](https://img.shields.io/badge/Language-AR%20%7C%20EN-orange)
![Status](https://img.shields.io/badge/Status-Active-brightgreen)

---

## 📑 جدول المحتويات / Table of Contents

- [نظرة عامة / Overview](#-نظرة-عامة--overview)
- [صور المشروع / Screenshots](#-صور-المشروع--screenshots)
- [متطلبات العتاد / Hardware Requirements](#-متطلبات-العتاد--hardware-requirements)
- [متطلبات البرمجيات / Software Requirements](#-متطلبات-البرمجيات--software-requirements)
- [التقنيات المستخدمة / Technologies Used](#-التقنيات-المستخدمة--technologies-used)
- [هيكل المشروع / Project Structure](#-هيكل-المشروع--project-structure)
- [التثبيت / Installation](#-التثبيت--installation)
- [الإعداد / Configuration](#-الإعداد--configuration)
- [التشغيل / Running the Project](#-التشغيل--running-the-project)
- [توصيلات العتاد / Hardware Wiring](#-توصيلات-العتاد--hardware-wiring)
- [المميزات / Features](#-المميزات--features)
- [تحسينات مستقبلية / Future Improvements](#-تحسينات-مستقبلية--future-improvements)
- [حلّ المشاكل / Troubleshooting](#-حلّ-المشاكل--troubleshooting)
- [الترخيص / License](#-الترخيص--license)
- [المساهمة / Contributing](#-المساهمة--contributing)
- [صاحب المشروع / Author](#-صاحب-المشروع--author)

---

## 🌐 نظرة عامة / Overview

**عربي:**
CyberGuard Assistant هو مساعد ذكي متخصّص في مجال الأمن السيبراني، مبنيّ على تقنية **RAG (Retrieval-Augmented Generation)** ويعمل بالكامل على **Raspberry Pi 5**. يدعم اللغتين العربية والإنجليزية مع كشف تلقائي للغة، ويوفّر تفاعلًا صوتيًا ونصيًا. يُستخدم كـ**كشك تفاعلي** في المؤسسات التعليمية والأمنية، ويعمل بوضعين: **Online** عبر Groq Cloud و**Offline** بالكامل على الجهاز.

**English:**
CyberGuard Assistant is an intelligent cybersecurity assistant built on **RAG (Retrieval-Augmented Generation)** technology, running fully on a **Raspberry Pi 5**. It supports Arabic and English with automatic language detection and allows both voice and text interaction. It's designed as an **interactive kiosk** for educational and security institutions, with two modes: **Online** via Groq Cloud and fully **Offline** on-device.

### 🎯 المشكلة التي يحلّها / The Problem It Solves

| عربي | English |
|---|---|
| فجوة بين وثائق الأمن السيبراني (غالبًا معقّدة) والمستخدم النهائي. | Gap between complex cybersecurity documentation and end users. |
| صعوبة الوصول لمساعد AI بلا إنترنت (خصوصًا في المختبرات المغلقة). | Difficulty accessing an AI assistant without internet (especially in isolated labs). |
| نقص المساعدات ثنائية اللغة (عربي/إنجليزي) على أجهزة منخفضة الموارد. | Lack of bilingual (Arabic/English) assistants on low-resource devices. |

### 👥 الفئة المستهدفة / Target Audience

- 🎓 **طلاب أمن المعلومات / Cybersecurity students**
- 🏫 **المختبرات التعليمية والفنية / Educational & technical labs**
- 🏢 **فرق SOC والاستجابة الأولية / SOC teams & first responders**
- 🔬 **الباحثون في مجال الـ Edge AI / Edge AI researchers**

### ✨ أهم المميزات / Key Highlights

- 🤖 **وضعان للتشغيل / Dual mode:** Offline (Llama-3.2-1B GGUF) + Online (Groq `llama-3.3-70b-versatile`)
- 🗣️ **صوت ونص / Voice & text:** faster-whisper (offline) + Groq Whisper-large-v3 (online) + Piper TTS
- 👤 **تعرّف الوجه / Face recognition:** InsightFace `buffalo_sc` — تسجيل دخول تلقائي
- 📚 **RAG محلي / Local RAG:** ChromaDB + embeddings متعدّدة اللغات
- 📎 **رفع مستندات آني / Live document ingestion:** PDF/TXT/MD مع تحليل فوري

---

## 🖼️ صور المشروع / Screenshots

> TODO: يحتاج إلى استكمال من قبل صاحب المشروع — أضف الصور في مجلد `docs/screenshots/`.

| الشاشة / Screen | الصورة / Image |
|---|---|
| Login screen | `docs/screenshots/login.png` |
| Chat screen (AR) | `docs/screenshots/chat_ar.png` |
| Chat screen (EN) | `docs/screenshots/chat_en.png` |
| Knowledge Base | `docs/screenshots/kb.png` |
| Settings | `docs/screenshots/settings.png` |
| Kiosk hardware setup | `docs/screenshots/kiosk.jpg` |

---

## 🖥️ متطلبات العتاد / Hardware Requirements

### القطع الأساسية / Core Components

| القطعة / Component | الإصدار / Version | الدور / Role | البديل / Alternative |
|---|---|---|---|
| **Raspberry Pi** | Pi 5 (8 GB RAM موصى به / 4 GB minimum) | الحاسوب الأساسي — يشغّل كل شيء / Main computer, runs everything | Pi 4 (8 GB) — أداء أبطأ بـ ~40% |
| **MicroSD Card** | 64 GB Class 10 A2 (Recommended) — 32 GB Min | نظام التشغيل + النماذج (~3 GB models) / OS + models | SSD عبر USB 3 للأداء الأفضل / USB 3 SSD |
| **Power Supply** | 5V / 5A USB-C (Official Pi 5 PSU) | تشغيل ثابت بلا `low voltage warning` / Stable power without throttling | 5V/3A يعمل لكن يقلّل الأداء |
| **Display** | HDMI touchscreen 7" 1024×600 (or 800×480) | واجهة المستخدم — دعم اللمس / Touch UI | أي شاشة HDMI + ماوس |
| **USB Microphone** | USB PnP Sound Device (44.1 kHz) | إدخال صوتي — يُستخدم مع `arecord` / Voice input via arecord | Bluetooth mic أو ReSpeaker HAT |
| **Speaker** | USB speaker أو 3.5 mm passive | إخراج صوت Piper TTS / Piper TTS output | HDMI audio |
| **Camera** | CSI OV5647 (via picamera2) أو USB webcam | تعرّف الوجه للـ login / Face recognition | Camera Module v2/v3 |
| **microSD Reader** | USB 3.0 preferred | لكتابة نظام التشغيل الأولي / Initial OS flashing | — |

### ملاحظات مهمة / Important Notes

- ⚡ **الطاقة حرجة / Power is critical:** يجب أن يكون `vcgencmd get_throttled` = `0x0`. أي throttling يكسر تحميل النماذج. / Any throttling breaks model loading.
- 🎙️ **بطاقة USB الصوت تعمل على 44100 Hz فقط / USB card runs only at 44.1 kHz** — الكود يعيد أخذ العينات تلقائيًا إلى 16 kHz للـ STT.
- 📷 **CSI camera على Pi 5 / CSI camera on Pi 5** — يتطلّب `python3-picamera2` مع symlinks للـ venv (انظر [Installation](#-التثبيت--installation)).
- 🔌 **Header GPIO غير مستخدم / GPIO header not used** — المشروع لا يتحكّم بأي عتاد خارجي عبر GPIO.

---

## 💾 متطلبات البرمجيات / Software Requirements

| البرنامج / Software | الإصدار / Version | ملاحظة / Note |
|---|---|---|
| **Raspberry Pi OS** | Debian 13 (Trixie) or Debian 12 (Bookworm) | Trixie الافتراضي لـ Pi 5 |
| **Python** | 3.13 (Trixie) or 3.11 (Bookworm) | numpy 2.x لـ 3.13 · numpy 1.x لـ 3.11 |
| **pip + venv** | latest | يُنشأ venv خاص للمشروع |
| **APT packages** | portaudio, ffmpeg, cmake, libopenblas, picamera2, libcamera-apps, v4l-utils, speech-dispatcher | انظر الأمر الكامل أدناه |
| **Groq API key** | *(للوضع online فقط / online mode only)* | مجاني — [console.groq.com](https://console.groq.com) |
| **Docker** | غير مطلوب / Not required | — |

---

## 🧰 التقنيات المستخدمة / Technologies Used

### الطبقات الأساسية / Core Stack

| التقنية / Technology | الدور / Role |
|---|---|
| **Python 3.11 / 3.13** | لغة التطوير الأساسية / Primary language |
| **PySide6 (Qt6)** | الواجهة الرسومية (Kiosk) / GUI kiosk framework |
| **QThread + Signals/Slots** | تنفيذ العمليات الثقيلة في الخلفية / Background workers |

### الذكاء الاصطناعي / AI Layer

| التقنية / Technology | الدور / Role |
|---|---|
| **llama-cpp-python** | تشغيل Llama-3.2-1B-Instruct-Q4_K_M محليًا (GGUF) / Local GGUF inference |
| **Groq SDK (`groq`)** | LLM سحابي — `llama-3.3-70b-versatile` مع fallback إلى `llama-3.1-8b-instant` |
| **faster-whisper** | STT محلي — Whisper `base` عبر CTranslate2 |
| **Groq Whisper `large-v3`** | STT سحابي — دقة أعلى للعربية / Higher Arabic accuracy |
| **piper-tts (1.4.x)** | تركيب صوت (Piper) — عربي (`ar_JO-kareem`) + إنجليزي (`en_US-amy`) |
| **sentence-transformers** | `paraphrase-multilingual-MiniLM-L12-v2` — تضمينات متعدّدة اللغات |
| **ChromaDB** | مخزن Vector محلي (persistent) للـ RAG |
| **pypdf** | استخراج نص PDF لإدخاله في الـ RAG |
| **InsightFace (`buffalo_sc`)** | كشف + تعرّف الوجه / Face detection & recognition |
| **onnxruntime** | تشغيل نماذج ONNX (embeddings + face) |

### العتاد والصوت / Hardware & Audio

| التقنية / Technology | الدور / Role |
|---|---|
| **picamera2** | التقاط من كاميرا CSI على Pi 5 |
| **opencv-python-headless** | التقاط من USB webcam + معالجة صور |
| **sounddevice + soundfile** | تشغيل TTS وقراءة WAV |
| **arecord (subprocess)** | تسجيل الميكروفون (يتجنّب صراع PipeWire + PortAudio) |
| **scipy** | إعادة أخذ عينات الصوت (44.1 kHz → 16 kHz) |

### النصّ والدعم اللغوي / Text & Localization

| التقنية / Technology | الدور / Role |
|---|---|
| **arabic-reshaper + python-bidi** | عرض العربية بشكل صحيح (ligatures + RTL) |

### الأدوات المساعدة / Utilities

| التقنية / Technology | الدور / Role |
|---|---|
| **python-dotenv** | تحميل `.env` |
| **loguru** | تسجيل مُهيكل مع rotation يومي |
| **SQLite (stdlib)** | حفظ المحادثات لكل مستخدم |
| **requests** | تحميل النماذج |
| **pytest + pytest-qt + pytest-timeout** | إطار الاختبارات |

---

## 🏗️ هيكل المشروع / Project Structure

```
cyberguard_assistant/
├── main.py                      # 🚀 نقطة الدخول / Entry point
├── requirements.txt             # 📦 حزم Python
├── setup.sh                     # 🛠️  سكربت الإعداد الآلي
├── pytest.ini                   # ⚙️  إعدادات pytest
├── .env.example                 # 🔑 قالب متغيّرات البيئة
├── PROGRESS.md                  # 📈 سجلّ التقدّم
│
├── config/                      # ⚙️  إعدادات المشروع
│   ├── settings.py              #    مسارات + ثوابت + مفاتيح
│   └── prompts.py               #    System prompts (AR + EN)
│
├── core/                        # 🧠 المنطق الأساسي (بلا UI)
│   ├── llm/                     #    - LLM (offline/online + manager)
│   ├── rag/                     #    - RAG (embeddings, vector store, retriever, loader)
│   ├── stt/                     #    - Speech-to-Text (offline/online + manager)
│   ├── tts/                     #    - Text-to-Speech (Piper)
│   ├── face/                    #    - Face (detector + recognizer + database)
│   ├── storage/                 #    - SQLite conversations (schema + repository)
│   └── conversation/            #    - Conversation orchestrator
│
├── services/                    # 🎧 خدمات العتاد
│   ├── audio_service.py         #    arecord + sounddevice + normalization
│   └── camera_service.py        #    picamera2 (CSI) + OpenCV (USB) fallback
│
├── ui/                          # 🖼️  الواجهة (PySide6)
│   ├── main_window.py           #    QMainWindow + stacked screens
│   ├── screens/                 #    login, register, chat, kb, settings, conversation_list
│   ├── widgets/                 #    chat_bubble, conversation_card, file_attachment_chip
│   ├── workers/                 #    chat, voice (STT), tts, face, document/kb ingest
│   └── style.qss                #    Qt stylesheet
│
├── utils/                       # 🧩 أدوات مشتركة
│   ├── logger.py                #    loguru + daily rotation
│   ├── platform_utils.py        #    Pi detection + device discovery
│   ├── audio_utils.py           #    audio helpers
│   └── text_utils.py            #    Arabic text processing
│
├── scripts/                     # 🛠️  سكربتات مساعدة
│   ├── download_models.sh       #    تحميل كل النماذج
│   ├── ingest_documents.py      #    إدخال مستندات لـ RAG
│   └── chat_cli.py              #    واجهة CLI للاختبار
│
├── tests/                       # 🧪 اختبارات (pytest — بعضها integration)
│
└── data/                        # 📂 بيانات runtime (كثير منها مُتجاهَل في git)
    ├── models/                  #    LLM/STT/TTS/embeddings/face (~3 GB)
    ├── knowledge_base/          #    ملفات RAG الأولية (samples)
    ├── faces/face_db.pkl        #    بيانات الوجوه المسجّلة
    ├── conversations.db         #    SQLite — محادثات المستخدمين
    ├── vector_db/               #    ChromaDB (يُعاد بناؤه)
    └── logs/                    #    سجلّات loguru اليومية
```

---

## 🚀 التثبيت / Installation

### 1) استنساخ المشروع / Clone

```bash
git clone https://github.com/<username>/cyberguard_assistant.git
cd cyberguard_assistant
```

> TODO: استبدل `<username>` بحساب GitHub الحقيقي بعد النشر.

### 2) تثبيت متطلبات النظام / System Dependencies

```bash
sudo apt update
sudo apt install -y \
    python3 python3-venv python3-dev python3-pip \
    libportaudio2 portaudio19-dev libsndfile1 \
    ffmpeg cmake build-essential libopenblas-dev \
    libcap-dev git speech-dispatcher v4l-utils \
    python3-picamera2 libcamera-apps
```

> **ملاحظة (Debian Trixie):** `libatlas-base-dev` غير موجود — استخدم `libopenblas-dev` فقط.

### 3) طريقة سريعة عبر السكربت / Quick via setup script

```bash
bash setup.sh
```

السكربت يُنشئ `venv`، يثبّت كل الحزم، ويحضّر symlinks لـ `picamera2`.
The script creates `venv`, installs everything, and prepares `picamera2` symlinks.

### 4) طريقة يدوية / Manual

```bash
# إنشاء venv
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip setuptools wheel

# تثبيت متطلبات Python
pip install -r requirements.txt

# ⚠️ llama-cpp-python يستغرق 30-60 دقيقة على Pi 5 (compile)
CMAKE_ARGS="-DLLAMA_NATIVE=OFF -DLLAMA_BLAS=ON -DLLAMA_BLAS_VENDOR=OpenBLAS" \
    pip install llama-cpp-python --no-binary llama-cpp-python

# ربط picamera2 بالـ venv (Pi 5 فقط)
SITE=$(python -c 'import site; print(site.getsitepackages()[0])')
for pkg in picamera2 libcamera videodev2 pykms pidng piexif; do
    ln -sf /usr/lib/python3/dist-packages/$pkg "$SITE/$pkg"
done
pip install simplejpeg
```

### 5) تحميل النماذج / Download models (~3 GB)

```bash
bash scripts/download_models.sh
```

يُحمّل النماذج التالية إلى `data/models/`:
- `Llama-3.2-1B-Instruct-Q4_K_M.gguf` (~771 MB)
- Piper voices: `ar_JO-kareem-medium` + `en_US-amy-medium`
- faster-whisper `base` (~142 MB)
- sentence-transformers `paraphrase-multilingual-MiniLM-L12-v2` (~118 MB)
- InsightFace `buffalo_sc`

---

## ⚙️ الإعداد / Configuration

### ملف البيئة / Environment File

```bash
cp .env.example .env
nano .env
```

**المفاتيح المطلوبة / Required keys:**

| المفتاح / Key | القيمة / Value | إلزامي؟ / Required? |
|---|---|---|
| `GROQ_API_KEY` | مفتاح من [console.groq.com](https://console.groq.com) | **فقط للوضع online / Online mode only** |
| `LLM_MODE` | `online` أو `offline` | اختياري (افتراضي: `offline`) |

### إعدادات إضافية / Advanced Settings

كلّ الثوابت في **`config/settings.py`**:

| الإعداد / Setting | الافتراضي / Default | الوصف / Description |
|---|---|---|
| `GROQ_PRIMARY_MODEL` | `llama-3.3-70b-versatile` | نموذج Groq الأساسي |
| `GROQ_FALLBACK_MODEL` | `llama-3.1-8b-instant` | fallback عند rate-limit |
| `GROQ_STT_MODEL` | `whisper-large-v3` | نموذج STT للعربية |
| `WHISPER_MODEL_SIZE` | `base` | حجم faster-whisper |
| `EMBEDDING_MODEL` | `paraphrase-multilingual-MiniLM-L12-v2` | embeddings للـ RAG |
| `CHUNK_SIZE`, `CHUNK_OVERLAP`, `TOP_K` | `500`, `50`, `4` | إعدادات chunking واسترجاع |
| `FACE_MATCH_THRESHOLD` | `0.5` | عتبة تطابق الوجه (كلما قلّ = أشدّ) |
| `MAX_HISTORY_TURNS` | `10` | عدد أزواج المحادثة في الذاكرة |
| `DEFAULT_LANGUAGE` | `None` | `None` = auto-detect. لا تضع `"ar"` |

### ملف runtime / Runtime state

- `settings.json` (يُنشأ آليًا) — يحفظ وضع LLM المختار من الواجهة (online/offline).

---

## ▶️ التشغيل / Running the Project

### تشغيل التطبيق الرسومي / Launch GUI

```bash
source venv/bin/activate
python main.py
```

**التسلسل المتوقّع / Expected flow:**
1. ⏳ Startup ~ 60–90 s (تحميل النماذج / model loading)
2. 🔐 شاشة تسجيل الدخول (كاميرا نشطة) / Login screen (camera active)
3. 🆕 إذا لم يُتعرَّف على وجهك → "مستخدم جديد" / "New User" for first-time registration
4. 💬 شاشة المحادثة (نص + صوت + رفع ملفات) / Chat screen (text + voice + upload)

### وضع kiosk (اختياري) / Kiosk mode (optional)

النافذة تفتح بـ `showMaximized()`، مناسبة لشاشة 800×480 أو 1024×600 لمس.
Window opens with `showMaximized()`, suited for 800×480 or 1024×600 touchscreens.

### واجهة CLI للاختبار / CLI for testing

```bash
python scripts/chat_cli.py
```

### تشغيل الاختبارات / Run tests

```bash
QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q --timeout=180
```

### إدخال مستندات في قاعدة المعرفة / Ingest documents

```bash
python scripts/ingest_documents.py path/to/document.pdf
```

---

## 🔌 توصيلات العتاد / Hardware Wiring

المشروع **لا يستخدم GPIO** ولا يحتاج breadboard أو jumper wires — كل الأجهزة توصيلها **plug-and-play**.
The project **does not use GPIO** — all peripherals are plug-and-play.

```mermaid
graph LR
    PSU[⚡ 5V/5A USB-C PSU] --> PI[🍓 Raspberry Pi 5]
    PI -->|CSI ribbon| CAM[📷 OV5647 Camera]
    PI -->|HDMI| DISP[🖥️ Touchscreen 7&quot;]
    PI -->|USB| MIC[🎤 USB Microphone]
    PI -->|USB / 3.5mm| SPK[🔊 Speaker]
    PI -->|microSD slot| SD[💾 microSD 64GB]
    DISP -->|USB touch| PI
```

**تسلسل التوصيل / Wiring sequence:**

1. **أدخل microSD** المفلاش بـ Raspberry Pi OS / Insert flashed microSD.
2. **وصّل CSI camera** بمنفذ CAM (ribbon متجه للـ HDMI) / Connect CSI to CAM port (ribbon facing HDMI).
3. **وصّل الشاشة** بـ HDMI0 + USB (للـ touch) / Connect display via HDMI0 + USB (touch).
4. **وصّل الميكروفون USB** / Plug in USB microphone.
5. **وصّل السماعة** (USB أو 3.5 mm) / Plug in speaker (USB or 3.5 mm).
6. **وصّل الطاقة أخيرًا** / Plug in power LAST.

---

## ⭐ المميزات / Features

- 🌗 **وضعان (Online/Offline) / Dual mode** — تبديل من الإعدادات دون إعادة تشغيل
- 🌍 **ثنائي اللغة / Bilingual** — عربي + إنجليزي مع كشف تلقائي
- 🎤 **إدخال صوتي Push-to-Talk / PTT voice input** — مع normalization آلي للميكروفون الهادئ
- 🔊 **إخراج Piper TTS / Piper TTS output** — صوتان (ذكوري عربي + أنثوي إنجليزي)
- 👤 **تسجيل دخول بالوجه / Face login** — InsightFace `buffalo_sc`، متعدّد المستخدمين
- 💬 **محادثات محفوظة لكل مستخدم / Per-user saved conversations** — SQLite
- 📎 **رفع ملفات آني / Live file upload** — PDF/TXT/MD مع RAG فوري
- 🔒 **وضع "المرفقات فقط" / Docs-only mode** — تقييد الإجابات على الوثائق المرفوعة
- 📚 **إدارة قاعدة المعرفة من الواجهة / Knowledge-base UI** — إضافة/حذف من الشاشة
- 🔄 **Fallback ذكي / Smart fallback** — Groq 70B → Groq 8B → Offline Llama
- 🧵 **workers مستقلة / Background workers** — LLM/STT/TTS/Face كل في QThread منفصل
- 🖼️ **دعم كاميرا CSI و USB / CSI & USB camera** — كشف تلقائي
- 📝 **logging مُهيكل / Structured logging** — loguru مع rotation يومي

---

## 🔭 تحسينات مستقبلية / Future Improvements

- [ ] 🔒 تشفير قاعدة بيانات الوجوه / Encrypt face database (`face_db.pkl`)
- [ ] 🌐 دعم لغات إضافية / Additional languages (Kurdish, Farsi, Turkish)
- [ ] 🧪 نموذج LLM محلي أكبر / Larger local LLM (Llama-3.2-3B) — يعتمد على RAM
- [ ] 📊 لوحة تحكّم للـ admin / Admin dashboard — إحصائيات + إدارة مستخدمين
- [ ] 🔍 دعم OCR للـ PDFs الممسوحة / OCR support for scanned PDFs
- [ ] 🗣️ Wake-word detection / كشف كلمة تنشيط ("Hey Cyber…")
- [ ] 🐳 حاوية Docker / Docker container (خصوصًا للـ dev on x86)
- [ ] 🔄 آلية تحديث ذاتية / Self-update mechanism (OTA)
- [ ] 📱 تطبيق مصاحب / Companion mobile app (عرض المحادثات)
- [ ] 🤖 Function calling / تفعيل tools داخل الـ LLM (fetch URL, run scan…)
- [ ] 📈 مقاييس أداء داخلية / Internal telemetry (latency, tokens/sec)

---

## 🛠️ حلّ المشاكل / Troubleshooting

| المشكلة / Problem | السبب / Cause | الحل / Solution |
|---|---|---|
| ⚡ Low voltage warning | Power supply ضعيف / weak PSU | استخدم 5V/5A رسمي |
| Camera not detected | كاميرا CSI غير مفعّلة / disabled | `sudo raspi-config` → Interfaces → Camera |
| `ALSA error: card not found` | USB mic غير موصول / not plugged | أعد التوصيل + أعد التطبيق |
| Groq API error 401 | مفتاح API خطأ / wrong key | تحقّق `.env` → `GROQ_API_KEY` |
| Groq API error 429 | تجاوز rate limit | انتقل لـ offline من الإعدادات |
| llama-cpp-python compile failed | مكتبات ناقصة / missing libs | `sudo apt install build-essential libopenblas-dev` |
| PySide6 install timeout | بطيء على ARM | `sudo apt install python3-pyside6` + symlink للـ venv |
| App freezes at startup | تحميل النماذج / model loading | طبيعي — انتظر 60-90 s |
| STT يكتشف لغة خاطئة / wrong STT language | AGC مفعّل | `amixer -c 2 sset 'Auto Gain Control' off` |
| USB mic quiet (-45 dBFS) | AGC + gain منخفض | `amixer -c 2 sset 'Mic' capture 100%` + `sudo alsactl store` |
| PipeWire `input overflow` | صراع PortAudio ↔ PipeWire | الكود يستخدم `arecord` subprocess بالفعل — لا تغيّر |
| numpy double-load مع picamera2 | ملفات `.pth` شاملة | استخدم symlinks للحزم المحدّدة فقط (كما في `setup.sh`) |
| bookworm-backports يكسر apt | conflict | `sudo rm /etc/apt/sources.list.d/bookworm-backports.list && sudo apt update` |

**سجلّات مفيدة / Useful logs:**

```bash
tail -f data/logs/*.log            # logs التطبيق
journalctl -u pipewire --user      # حالة PipeWire
vcgencmd get_throttled              # يجب 0x0
```

---

## 📄 الترخيص / License

هذا المشروع مرخّص تحت **MIT License** — انظر أدناه.
This project is licensed under the **MIT License** — see below.

```
MIT License

Copyright (c) 2026 Ali — Kut Technical Institute, Middle Technical University

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.
```

---

## 🤝 المساهمة / Contributing

المساهمات مرحّب بها! اتّبع الخطوات التالية / Contributions welcome! Please follow:

1. **Fork** المشروع / the repository.
2. أنشئ فرعًا جديدًا / Create a feature branch:
   ```bash
   git checkout -b feature/amazing-feature
   ```
3. التزم بمعايير الكود / Follow code standards:
   - **PEP 8** + **type hints** إلزامية.
   - تعليقات بالإنجليزية فقط، للحالات غير الواضحة.
   - كل عملية ثقيلة في **`QThread`** مع signals/slots.
   - أي ميزة جديدة تحتاج **اختبارات** في `tests/`.
4. شغّل الاختبارات / Run tests:
   ```bash
   QT_QPA_PLATFORM=offscreen python -m pytest tests/ -q
   ```
5. Commit + Push + Open Pull Request.

**قبل فتح PR / Before opening a PR:**
- ✅ الاختبارات كلها تنجح / All tests pass.
- ✅ حدّث `PROGRESS.md` إذا أضفت feature كبير.
- ✅ اذكر الميزة والمشكلة التي تحلّها في وصف الـ PR.

**تقارير المشاكل / Bug reports:** استخدم GitHub Issues مع:
- الجهاز والـ OS
- خطوات إعادة الإنتاج
- مقتطف من `data/logs/`

---

## 👤 صاحب المشروع / Author

**Ali**
- 🏫 **المؤسسة / Institution:** Kut Technical Institute, Middle Technical University
- 📧 **البريد / Email:** ali.nael.tech@gmail.com
- 🐙 **GitHub:** > TODO: أضف رابط GitHub
- 💼 **LinkedIn:** > TODO: أضف رابط LinkedIn

---

## 🙏 شكر وامتنان / Acknowledgments

- [**Anthropic**](https://anthropic.com) — Claude AI ساعد في بناء المشروع
- [**Meta**](https://ai.meta.com/llama/) — نماذج Llama مفتوحة المصدر
- [**Groq**](https://groq.com) — inference سحابي سريع
- [**InsightFace**](https://github.com/deepinsight/insightface) — تعرّف الوجوه
- [**Piper TTS**](https://github.com/rhasspy/piper) — تركيب صوت طبيعي
- [**faster-whisper**](https://github.com/SYSTRAN/faster-whisper) — تفريغ صوت offline
- [**PySide6 / Qt**](https://doc.qt.io/qtforpython/) — واجهة Qt6
- [**ChromaDB**](https://www.trychroma.com/) — قاعدة vector store
- [**sentence-transformers**](https://www.sbert.net/) — embeddings متعدّدة اللغات
- **Kut Technical Institute — Middle Technical University** — الدعم الأكاديمي

---

<div align="center">

**Made with ❤️ in Iraq — for the Arabic-speaking cybersecurity community**

</div>
