# CyberGuard Assistant — Project Progress

## آخر تحديث
2026-05-09 | 23:10

## حالة المشروع العامة
**90% مكتمل** — يعمل بشكل كامل في online mode؛ offline LLM (Llama-3.2-1B) مثبَّت وجاهز؛ STT/TTS المحلي غير مكتمل (نماذج غير محمَّلة).

---

## الميزات المكتملة

### من PROMPT.md الأصلي (المراحل 1–11):

| # | المرحلة | الحالة | ملاحظة |
|---|---------|--------|--------|
| 1 | Skeleton — هيكل المشروع | ✅ | config, utils, core/__init__, scripts, .gitignore |
| 2 | إعداد .env (مفتاح Groq) | ✅ | .env يحتوي GROQ_API_KEY، settings.py يقرأه |
| 3 | Audio + Camera services | ✅ | AudioService، OpenCVCameraService مع auto-detect |
| 4 | Face module | ✅ | FaceDetector (InsightFace buffalo_sc)، FaceRecognizer، FaceDatabase |
| 5 | STT + TTS | ✅ (جزئي) | Online STT (Groq) ✅ ؛ Offline STT ❌ نموذج غير محمَّل؛ TTS spd-say fallback ✅ |
| 6a | offline_llm.py | ✅ | llama-cpp-python، GGUF |
| 6b | online_llm.py + fallback chain | ✅ | 3-tier: primary→fallback→offline |
| 6c | llm_manager.py | ✅ | mode persistence في settings.json |
| 7 | RAG pipeline | ✅ | DocumentLoader→EmbeddingService→VectorStore→RAGRetriever، 450 مستند |
| 8 | conversation_service | ✅ | RAG + LLM + history + docs-only mode |
| 9 | GUI screens | ✅ | Login، Register، Chat، Settings، Conversations، KnowledgeBase |
| 10 | Workers integration (QThread) | ✅ | ChatWorker، FaceWorker، VoiceWorker، TTSWorker |
| 11 | Polish | ✅ | error handling، graceful degradation، dark theme QSS |

### الميزات الإضافية (ما بعد MVP):

| الميزة | الحالة | التفاصيل |
|--------|--------|---------|
| زر تسجيل الخروج (Logout) | ✅ | QMessageBox تأكيد → مسح session → Login |
| حفظ المحادثات (SQLite) | ✅ | ConversationDB + Repository، شاشة قائمة المحادثات |
| تحليل ملفات مرفقة | ✅ | PDF/TXT → chunks → per-conv VectorStore |
| وضع "وثائق فقط" | ✅ | cosine threshold 0.6، fallback إلى global KB |
| إدارة Knowledge Base | ✅ | رفع/حذف ملفات، ingest تلقائي، 450 مستند |
| Offline LLM | ✅ | Llama-3.2-1B-Instruct-Q4_K_M.gguf (771 MB) مثبَّت |
| تناسق أزرار الواجهة | ✅ | btnIcon / btnLogoutIcon / btnSecondary |
| TTS بـ spd-say | ✅ | fallback عند غياب AudioService |
| "أنا أستمع" عند push-to-talk | ✅ | recording_started → speak() |
| PDF 0 chunks إصلاح | ✅ | pypdf مضاف |
| Docs-only fallback لـ global KB | ✅ | عند خلو per-conv VectorStore |
| mode switch في الإعدادات | ✅ | set_llm_mode() → LLMManager.set_mode() |
| كاميرا auto-detect | ✅ | يمسح indices 0-9 تلقائياً |
| v4l2loopback كاميرا افتراضية | ✅ | لـ VMware (يُحمَّل عند الإقلاع) |

---

## بنية الملفات الفعلية

```
cyberguard_assistant/
├── main.py                          # Bootstrap كامل
├── requirements.txt                 # 18 dependency مباشرة
├── .env                             # GROQ_API_KEY (لا يُرفع لـ git)
├── config/
│   ├── settings.py                  # مسارات + إعدادات + env
│   └── prompts.py                   # system prompts (AR + EN)
├── core/
│   ├── llm/
│   │   ├── base_llm.py              # ABC
│   │   ├── offline_llm.py           # llama-cpp-python
│   │   ├── online_llm.py            # Groq 3-tier fallback
│   │   └── llm_manager.py           # mode switching + persistence
│   ├── rag/
│   │   ├── document_loader.py       # PDF/TXT → Chunk[]
│   │   ├── embeddings.py            # sentence-transformers
│   │   ├── vector_store.py          # ChromaDB (global + per-conv)
│   │   └── retriever.py             # query + rerank
│   ├── stt/
│   │   ├── offline_stt.py           # faster-whisper (نموذج غير محمَّل)
│   │   ├── online_stt.py            # Groq Whisper API
│   │   └── stt_manager.py           # online/offline switching
│   ├── tts/
│   │   └── piper_tts.py             # Piper + spd-say fallback
│   ├── face/
│   │   ├── face_detector.py         # InsightFace buffalo_sc
│   │   ├── face_recognizer.py       # cosine similarity matching
│   │   └── face_database.py         # pickle store
│   ├── conversation/
│   │   └── conversation_service.py  # RAG + LLM + docs-only
│   └── storage/
│       ├── conversation_db.py       # SQLite schema + init
│       └── conversation_repository.py # CRUD
├── services/
│   ├── audio_service.py             # mic + speaker (sounddevice)
│   └── camera_service.py            # OpenCV + Pi + auto-detect
├── ui/
│   ├── main_window.py               # QMainWindow + navigation
│   ├── style.qss                    # Dark cyberpunk theme
│   ├── screens/
│   │   ├── login_screen.py          # face login + skip
│   │   ├── register_screen.py       # 5-capture registration
│   │   ├── chat_screen.py           # streaming chat + file attach
│   │   ├── conversation_list_screen.py # SQLite conversation list
│   │   ├── settings_screen.py       # mode + language + KB
│   │   └── knowledge_base_screen.py # file management
│   ├── widgets/
│   │   ├── chat_bubble.py
│   │   ├── conversation_card.py
│   │   └── file_attachment_chip.py
│   └── workers/
│       ├── chat_worker.py           # QThread: LLM streaming
│       ├── face_worker.py           # QThread: continuous detection
│       ├── voice_worker.py          # QThread: push-to-talk STT
│       ├── tts_worker.py            # QThread: TTS queue
│       ├── document_ingest_worker.py # QThread: file → VectorStore
│       └── kb_ingest_worker.py      # QThread: KB file ingest
├── utils/
│   ├── logger.py                    # loguru
│   ├── platform_utils.py            # Pi detection، audio device scan
│   ├── text_utils.py                # detect_language، arabic helpers
│   └── audio_utils.py
├── scripts/
│   ├── chat_cli.py                  # CLI test للـ LLM
│   └── ingest_documents.py          # batch KB ingest
├── tests/                           # 21 test file، 281 test
│   ├── test_audio_service.py        (20 tests)
│   ├── test_camera_service.py       (10 tests)
│   ├── test_conversation_db.py      (9 tests)
│   ├── test_conversation_repository.py (16 tests)
│   ├── test_conversation_service.py (14 tests)
│   ├── test_docs_only_mode.py       (18 tests)
│   ├── test_document_ingest.py      (16 tests)
│   ├── test_face_module.py          (24 tests)
│   ├── test_knowledge_base.py       (18 tests)
│   ├── test_offline_llm.py          (8 tests)
│   ├── test_online_llm.py           (12 tests)
│   ├── test_polish.py               (10 tests)
│   ├── test_rag_pipeline.py         (23 tests)
│   ├── test_stt.py                  (13 tests)
│   ├── test_tts.py                  (13 tests)
│   ├── test_ui_screens.py           (33 tests)
│   └── test_workers.py              (18 tests)
└── data/
    ├── models/
    │   ├── llm/Llama-3.2-1B-Instruct-Q4_K_M.gguf  (771 MB) ✅
    │   ├── embeddings/sentence-transformers_paraphrase-multilingual-MiniLM-L12-v2/ (449 MB) ✅
    │   ├── face/models/buffalo_sc/  (16 MB) ✅
    │   ├── stt/                     ← فارغ (نموذج Whisper غير محمَّل) ❌
    │   └── tts/                     ← فارغ (أصوات Piper غير محمَّلة) ❌
    ├── vector_db/                   # ChromaDB (450 مستند في cyberguard_kb)
    ├── conversations.db             # SQLite
    ├── knowledge_base/              # ملفات KB المرفوعة
    └── faces/                       # face_db.pkl (فارغ — لا وجوه مسجَّلة)
```

---

## حالة الاختبارات

| البند | القيمة |
|-------|--------|
| **إجمالي** | **281 test** |
| **ناجح** | **281 ✅** |
| **فاشل** | **0** |
| **متجاوز** | **0** |
| آخر تشغيل | 2026-05-09 ← 281 passed in 170s |

---

## مشاكل معروفة

| # | المشكلة | الخطورة | الحل |
|---|---------|---------|------|
| 1 | **STT offline غير متاح** — `data/models/stt/` فارغ | متوسطة | تنزيل faster-whisper base model |
| 2 | **TTS Piper غير متاح** — `data/models/tts/` فارغ، يستخدم spd-say | منخفضة | تنزيل أصوات Piper ar_JO + en_US |
| 3 | **الكاميرا افتراضية** — VMware بلا webcam حقيقي، يعرض test pattern | منخفضة | ربط webcam عبر VMware USB passthrough |
| 4 | `n_ctx_seq (2048) < n_ctx_train (131072)` | تحذير فقط | رفع n_ctx في OfflineLLM إلى 4096 إن أردت |
| 5 | **وجوه فارغة** — لا وجوه مسجَّلة في face_db.pkl | منخفضة | تسجيل وجه من شاشة Register |
| 6 | **startup بطيء** — ~45 ثانية حتى ConversationService ready | منخفضة | lazy loading مستقبلاً |

---

## المكتبات والنماذج المثبَّتة

```
Python        : 3.11.x
Virtual env   : venv/  (~/Desktop/cyberguard_assistant/venv)
OS            : Ubuntu Linux (VMware x86_64)

النماذج المحمَّلة:
  ✅ Llama-3.2-1B-Instruct-Q4_K_M.gguf     771 MB  (CPU, n_ctx=2048)
  ✅ paraphrase-multilingual-MiniLM-L12-v2  449 MB  (embeddings, dim=384)
  ✅ InsightFace buffalo_sc                  16 MB  (det_500m + w600k_mbf)
  ❌ faster-whisper base                     —      (لم يُنزَّل بعد)
  ❌ Piper ar_JO + en_US                    —      (لم يُنزَّل بعد)
```

---

## الإعدادات المطلوبة

```
.env:
  GROQ_API_KEY=...        ← موجود ✅

ChromaDB:
  data/vector_db/         ← مهيأة، 450 مستند ✅

SQLite:
  data/conversations.db   ← مهيأة ✅

v4l2loopback (VMware):
  /etc/modules-load.d/v4l2loopback.conf   ← يُحمَّل عند الإقلاع ✅
  /etc/systemd/system/cyberguard-camera.service ← يُشغَّل عند الإقلاع ✅
```

---

## كيفية استئناف العمل في جلسة جديدة

### 1. التحقق السريع من البيئة:
```bash
cd ~/Desktop/cyberguard_assistant
source venv/bin/activate
python -c "import sentence_transformers, chromadb, groq, llama_cpp; print('Core libs OK')"
```

### 2. تشغيل الاختبارات:
```bash
python -m pytest tests/ -q --tb=line --timeout=120
# متوقع: 281 passed
```

### 3. تشغيل التطبيق:
```bash
# تأكد من تشغيل الكاميرا الافتراضية أولاً (VMware فقط)
pgrep -f "ffmpeg.*v4l2" || ffmpeg -f lavfi -i testsrc=size=640x480:rate=30 -vf format=yuv420p -f v4l2 /dev/video0 -loglevel error &

DISPLAY=:0 python main.py
```

### 4. إذا /dev/video0 غير موجود:
```bash
modprobe v4l2loopback devices=1 video_nr=0 card_label="CyberGuard Camera" exclusive_caps=1
ffmpeg -f lavfi -i testsrc=size=640x480:rate=30 -vf format=yuv420p -f v4l2 /dev/video0 -loglevel error &
```

---

## المهام التالية (للجلسة القادمة)

### أولوية عالية:
- [ ] **تنزيل نموذج Whisper** للـ STT المحلي:
  ```bash
  # faster-whisper يحتاج نموذج في data/models/stt/
  python -c "from faster_whisper import WhisperModel; WhisperModel('base', download_root='data/models/stt/')"
  ```
- [ ] **تسجيل وجه حقيقي** عبر شاشة Register (حالياً face_db.pkl فارغ)

### أولوية متوسطة:
- [ ] **تنزيل أصوات Piper** (ar_JO + en_US) إلى `data/models/tts/` لـ TTS أفضل من spd-say
- [ ] **اختبار offline mode كامل**: تغيير الإعدادات → offline، إرسال رسالة، التحقق من Llama-3.2-1B يرد
- [ ] **تحسين startup**: تحميل النماذج بشكل lazy/async بدلاً من sequential

### اختياري:
- [ ] نشر على Raspberry Pi (ARM64) — اختبر requirements.txt على Pi
- [ ] Markdown rendering في فقاعات المحادثة (حاليًا plain text)
- [ ] تعديل n_ctx في OfflineLLM من 2048 إلى 4096 لسياق أطول

---

## ملاحظات مهمة للجلسة القادمة

1. **ChatWorker.done لا finished** — `finished` يتعارض مع إشارة QThread المدمجة؛ لا تغيّره.
2. **numpy < 2.0 إلزامي** — numpy 2.x يكسر onnxruntime؛ مثبَّت 1.26.4.
3. **TRANSFORMERS_OFFLINE=1** — اضبطه قبل تحميل embedding model إذا لم يكن هناك إنترنت.
4. **VoiceWorker/TTSWorker stop()** — sentinel فقط في queue، لا `_running=False` مباشرةً.
5. **FaceWorker._running=True في __init__** — لتجنب race condition مع stop().
6. **tests: processEvents() بعد worker.wait()** — لتسليم QueuedConnection signals.
7. **set_llm_mode() wire** — `_on_settings_saved` → `_chat_service.set_llm_mode(mode)` → `LLMManager.set_mode()`.
8. **الكاميرا VMware** — v4l2loopback + ffmpeg test pattern. لربط webcam حقيقي: VM menu → Removable Devices → Connect.
9. **Groq models** — primary: `llama-3.3-70b-versatile`؛ fallback: `llama-3.1-8b-instant`؛ لا `mixtral-8x7b-32768` (محذوف من Groq).
10. **docs-only fallback** — إذا per-conv VectorStore فارغ، يستخدم global KB (`cyberguard_kb`).

---

## أوامر سريعة مفيدة

```bash
# Backup خفيف (بدون venv + بدون نماذج)
cd ~/Desktop && tar \
  --exclude='cyberguard_assistant/venv' \
  --exclude='cyberguard_assistant/data/models' \
  --exclude='cyberguard_assistant/data/vector_db' \
  --exclude='cyberguard_assistant/__pycache__' \
  --exclude='cyberguard_assistant/.pytest_cache' \
  -czf cyberguard_backup_$(date +%Y%m%d_%H%M).tar.gz cyberguard_assistant/

# Backup كامل (بدون venv فقط)
cd ~/Desktop && tar \
  --exclude='cyberguard_assistant/venv' \
  --exclude='cyberguard_assistant/__pycache__' \
  --exclude='cyberguard_assistant/.pytest_cache' \
  -czf cyberguard_full_backup_$(date +%Y%m%d_%H%M).tar.gz cyberguard_assistant/

# Restore
cd ~/Desktop && tar -xzf cyberguard_backup_YYYYMMDD_HHMM.tar.gz

# git log
git log --oneline -5

# تشغيل اختبار واحد
python -m pytest tests/test_ui_screens.py -v --tb=short
```
