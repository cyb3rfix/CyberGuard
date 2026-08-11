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
LLM_MODE = os.getenv("LLM_MODE", "offline")  # "offline" | "online"
OFFLINE_LLM_PATH = MODELS_DIR / "llm" / "Llama-3.2-1B-Instruct-Q4_K_M.gguf"
LLM_N_CTX = 2048
# Cap CPU threads so llama.cpp doesn't saturate all 4 Pi cores at 100%
# during generation — the peak current draw was sagging the power rail
# and browning out the display. 2 threads keeps generation speed close
# to a full-core run (llama.cpp is memory-bandwidth bound past 2-3
# threads on the Pi 5) while leaving CPU headroom for the GUI + display
# compositor.
_LLM_MAX_THREADS = 2
LLM_N_THREADS = min(_LLM_MAX_THREADS, os.cpu_count() or _LLM_MAX_THREADS)
LLM_N_BATCH = 256
LLM_TEMPERATURE = 0.7

# === Groq ===
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_PRIMARY_MODEL = "llama-3.3-70b-versatile"
GROQ_FALLBACK_MODEL = "llama-3.1-8b-instant"
GROQ_STT_MODEL = "whisper-large-v3"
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
# Cosine-distance cutoff for RAG context injection. Chunks whose
# distance exceeds this are dropped as "not relevant enough" — this
# prevents unrelated user questions from being answered against
# whatever the KB's dominant topic happens to be (e.g., a
# cybersecurity PDF full of "Log Analysis" chapters). Cosine distance
# ranges 0 (identical) → 2 (opposite); ≤0.7 empirically corresponds
# to reasonably-on-topic passages for this embedding model.
RAG_MAX_DISTANCE = 0.75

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

# === Conversation ===
MAX_HISTORY_TURNS = 10  # pairs (user + assistant) kept in memory
CONVERSATIONS_DB_PATH = DATA_DIR / "conversations.db"

# === UI ===
WINDOW_SIZE = (800, 480)
DEFAULT_LANGUAGE = None  # None = Whisper auto-detects spoken language
