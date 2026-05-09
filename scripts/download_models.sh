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
