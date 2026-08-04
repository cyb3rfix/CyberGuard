#!/bin/bash
# CyberGuard Assistant — Setup Script
# Auto-detects Python version and installs all dependencies
# Supports: Raspberry Pi 5, Debian 13 (Trixie), Python 3.11/3.13

set -e

# ─── Colors ────────────────────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m'

# ─── Helpers ───────────────────────────────────────────────────────────────────
print_header() {
    echo ""
    echo -e "${BOLD}${BLUE}══════════════════════════════════════════════════${NC}"
    echo -e "${BOLD}${BLUE}  🛡️  CyberGuard Assistant — Setup${NC}"
    echo -e "${BOLD}${BLUE}══════════════════════════════════════════════════${NC}"
    echo ""
}

print_step() {
    echo -e "\n${BOLD}${CYAN}▶ $1${NC}"
}

print_success() {
    echo -e "${GREEN}  ✅ $1${NC}"
}

print_error() {
    echo -e "${RED}  ❌ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}  ⚠️  $1${NC}"
}

print_info() {
    echo -e "     $1"
}

# ─── Step 1: Prerequisites ────────────────────────────────────────────────────
check_prerequisites() {
    print_step "Step 1/10 — Checking prerequisites | التحقّق من المتطلبات الأساسية"

    # Architecture
    ARCH=$(uname -m)
    if [ "$ARCH" = "aarch64" ]; then
        print_success "Architecture: aarch64 (Raspberry Pi 5)"
    else
        print_warning "Architecture: $ARCH (not aarch64 — may work, untested)"
    fi

    # OS
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        print_info "OS: $PRETTY_NAME"
    fi

    # Disk space (>= 5 GB free)
    FREE_KB=$(df -k . | tail -1 | awk '{print $4}')
    FREE_GB=$(echo "scale=1; $FREE_KB / 1048576" | bc 2>/dev/null || echo "?")
    if [ "$FREE_KB" -lt 5242880 ] 2>/dev/null; then
        print_error "Free disk space: ${FREE_GB} GB — need at least 5 GB"
        echo ""
        echo -e "${RED}  Free up space and re-run setup.sh${NC}"
        exit 1
    else
        print_success "Free disk space: ${FREE_GB} GB"
    fi
}

# ─── Step 2: Power Check ──────────────────────────────────────────────────────
check_power() {
    print_step "Step 2/10 — Checking power supply | التحقّق من مصدر الطاقة"

    if command -v vcgencmd &>/dev/null; then
        THROTTLED=$(vcgencmd get_throttled 2>/dev/null | cut -d= -f2)
        if [ "$THROTTLED" = "0x0" ]; then
            print_success "Power OK: $THROTTLED (no throttling)"
        else
            print_error "Power issue detected: $THROTTLED"
            print_info "المشكلة: مصدر الطاقة ضعيف — يجب 5V/5A رسمي"
            print_info "Problem: Weak power supply — use official 5V/5A"
            print_info "البناء سيكون بطيئاً جداً أو سيفشل / Build will be very slow or fail"
            echo ""
            read -r -p "  Continue anyway? (y/N): " CONTINUE_POWER
            if [ "$CONTINUE_POWER" != "y" ] && [ "$CONTINUE_POWER" != "Y" ]; then
                echo "Aborted. Fix power supply first."
                exit 1
            fi
        fi
    else
        print_warning "vcgencmd not found — skipping power check"
    fi
}

# ─── Step 3: Internet Check ───────────────────────────────────────────────────
check_internet() {
    print_step "Step 3/10 — Checking internet | التحقّق من الاتصال بالإنترنت"

    if ping -4 -c 2 -W 5 google.com &>/dev/null 2>&1; then
        print_success "Internet: Connected"
    elif ping -4 -c 2 -W 5 8.8.8.8 &>/dev/null 2>&1; then
        print_success "Internet: Connected (via IP)"
    else
        print_warning "Internet: Not reachable — online features will be unavailable"
        print_info "سيعمل التطبيق في الوضع المحلي فقط / App will run in offline mode only"
    fi
}

# ─── Step 4: Detect Python ────────────────────────────────────────────────────
detect_python() {
    print_step "Step 4/10 — Detecting Python | الكشف عن Python"

    PYTHON=""
    for candidate in python3.13 python3.11 python3; do
        if command -v "$candidate" &>/dev/null; then
            VER=$($candidate --version 2>&1 | awk '{print $2}')
            MAJOR=$(echo "$VER" | cut -d. -f1)
            MINOR=$(echo "$VER" | cut -d. -f2)
            if [ "$MAJOR" -eq 3 ] && [ "$MINOR" -ge 11 ]; then
                PYTHON="$candidate"
                print_success "Found: $candidate ($VER)"
                break
            fi
        fi
    done

    if [ -z "$PYTHON" ]; then
        print_error "No suitable Python found (need 3.11 or 3.13)"
        print_info "Install: sudo apt install python3"
        exit 1
    fi

    # Save Python minor version for later use
    PYTHON_MINOR=$($PYTHON --version 2>&1 | awk '{print $2}' | cut -d. -f2)
    PYTHON_VERSION_FULL=$($PYTHON --version 2>&1 | awk '{print $2}')
}

# ─── Step 5: System Dependencies ─────────────────────────────────────────────
install_system_deps() {
    print_step "Step 5/10 — System dependencies | متطلبات النظام"

    MISSING_PKGS=()
    for pkg in python3-venv python3-dev ffmpeg cmake build-essential libopenblas-dev \
               libsndfile1 libcap-dev git v4l-utils; do
        if ! dpkg -l "$pkg" &>/dev/null 2>&1; then
            MISSING_PKGS+=("$pkg")
        fi
    done

    if [ ${#MISSING_PKGS[@]} -eq 0 ]; then
        print_success "All system packages already installed"
    else
        print_warning "Missing packages: ${MISSING_PKGS[*]}"
        echo ""
        echo -e "  ${YELLOW}Run this command in a separate terminal:${NC}"
        echo -e "  ${BOLD}sudo apt update && sudo apt install -y \\"
        echo "    python3 python3-venv python3-dev python3-pip \\"
        echo "    libportaudio2 portaudio19-dev libsndfile1 ffmpeg \\"
        echo "    cmake build-essential libopenblas-dev \\"
        echo "    libcap-dev git speech-dispatcher v4l-utils \\"
        echo -e "    python3-picamera2 libcamera-apps${NC}"
        echo ""
        read -r -p "  Press Enter after installing system packages, or Ctrl+C to abort: "
    fi
}

# ─── Step 6: Create venv ──────────────────────────────────────────────────────
create_venv() {
    print_step "Step 6/10 — Creating virtual environment | إنشاء البيئة الافتراضية"

    if [ -d "venv" ] && [ -f "venv/bin/python" ]; then
        EXISTING_VER=$(venv/bin/python --version 2>&1 | awk '{print $2}')
        print_success "venv exists ($EXISTING_VER) — reusing"
    else
        print_info "Creating venv with $PYTHON ($PYTHON_VERSION_FULL)..."
        $PYTHON -m venv venv
        print_success "venv created"
    fi

    # Upgrade pip
    venv/bin/pip install --quiet --upgrade pip setuptools wheel
    print_success "pip upgraded: $(venv/bin/pip --version | awk '{print $2}')"
}

# ─── Step 7: Install pip groups ───────────────────────────────────────────────
install_pip_groups() {
    print_step "Step 7/10 — Installing Python packages | تثبيت حزم Python"
    PIP="venv/bin/pip"
    PYBIN="venv/bin/python"

    install_group() {
        local name="$1"; shift
        local check="$1"; shift
        local packages=("$@")
        echo -n "     Installing $name... "
        if $PYBIN -c "$check" &>/dev/null 2>&1; then
            echo -e "${GREEN}already installed${NC}"
            return 0
        fi
        if $PIP install --quiet "${packages[@]}" 2>&1; then
            if $PYBIN -c "$check" &>/dev/null 2>&1; then
                echo -e "${GREEN}✅ OK${NC}"
            else
                echo -e "${RED}❌ import check failed${NC}"
                return 1
            fi
        else
            echo -e "${RED}❌ pip install failed${NC}"
            return 1
        fi
    }

    install_group "Group 1 — Basics" \
        "import numpy, dotenv, loguru, requests, scipy" \
        numpy python-dotenv loguru requests scipy

    install_group "Group 2 — Audio" \
        "import sounddevice, soundfile" \
        sounddevice soundfile

    install_group "Group 3 — RAG" \
        "import sentence_transformers, chromadb, pypdf" \
        sentence-transformers chromadb pypdf

    install_group "Group 4 — Groq API" \
        "import groq" \
        groq

    install_group "Group 5 — Speech" \
        "import faster_whisper, piper" \
        faster-whisper piper-tts

    install_group "Group 6 — Face" \
        "import insightface, onnxruntime, cv2" \
        insightface onnxruntime opencv-python-headless

    install_group "Group 7 — Arabic text" \
        "import arabic_reshaper, bidi" \
        arabic-reshaper python-bidi

    install_group "Group 8 — GUI" \
        "from PySide6.QtWidgets import QApplication" \
        PySide6

    install_group "Group 9 — Testing" \
        "import pytest" \
        pytest pytest-timeout pytest-qt

    # Group 10 — llama-cpp-python (slow, optional)
    echo -n "     Installing Group 10 — LLM local (may take 30-60 min on Pi 5)... "
    if $PYBIN -c "import llama_cpp" &>/dev/null 2>&1; then
        echo -e "${GREEN}already installed${NC}"
    else
        print_info ""
        print_warning "llama-cpp-python compile will take 30-60 minutes on Pi 5"
        read -r -p "     Install now? (Y/n): " INSTALL_LLAMA
        if [ "$INSTALL_LLAMA" != "n" ] && [ "$INSTALL_LLAMA" != "N" ]; then
            CMAKE_ARGS="-DLLAMA_NATIVE=OFF -DLLAMA_BLAS=ON -DLLAMA_BLAS_VENDOR=OpenBLAS" \
                $PIP install llama-cpp-python --no-binary llama-cpp-python
            if $PYBIN -c "import llama_cpp" &>/dev/null 2>&1; then
                print_success "llama-cpp-python installed"
            else
                print_warning "llama-cpp-python failed — offline LLM unavailable, online mode will work"
            fi
        else
            print_warning "Skipped — offline LLM unavailable"
        fi
    fi

    # picamera2 symlinks (Pi only)
    if [ "$ARCH" = "aarch64" ] && [ -d "/usr/lib/python3/dist-packages/picamera2" ]; then
        echo -n "     Setting up picamera2 symlinks... "
        SITE=$($PYBIN -c 'import site; print(site.getsitepackages()[0])')
        for pkg in picamera2 libcamera videodev2 pykms pidng piexif; do
            SRC="/usr/lib/python3/dist-packages/$pkg"
            [ -e "$SRC" ] && ln -sf "$SRC" "$SITE/$pkg" 2>/dev/null || true
        done
        # prctl
        PRCTL_PY="/usr/lib/python3/dist-packages/prctl.py"
        [ -f "$PRCTL_PY" ] && ln -sf "$PRCTL_PY" "$SITE/prctl.py" 2>/dev/null || true
        PRCTL_SO=$(ls /usr/lib/python3/dist-packages/_prctl*.so 2>/dev/null | head -1)
        [ -n "$PRCTL_SO" ] && ln -sf "$PRCTL_SO" "$SITE/$(basename "$PRCTL_SO")" 2>/dev/null || true
        # simplejpeg
        $PIP install --quiet simplejpeg 2>/dev/null || true
        echo -e "${GREEN}✅ done${NC}"
    fi
}

# ─── Step 8: Verify Models ────────────────────────────────────────────────────
verify_models() {
    print_step "Step 8/10 — Verifying models | التحقّق من النماذج"

    MODEL_OK=true

    check_model() {
        local label="$1"
        local path="$2"
        if [ -e "$path" ]; then
            SIZE=$(du -sh "$path" 2>/dev/null | cut -f1)
            print_success "$label: $SIZE"
        else
            print_warning "$label: NOT FOUND at $path"
            MODEL_OK=false
        fi
    }

    check_model "LLM (Llama GGUF)" "data/models/llm"
    check_model "TTS (Piper voices)" "data/models/tts"
    check_model "Embeddings" "data/models/embeddings"
    check_model "STT (faster-whisper)" "data/models/stt"
    check_model "Face (buffalo_sc)" "data/models/face"

    if [ "$MODEL_OK" = false ]; then
        print_warning "Some models missing — run: bash scripts/download_models.sh"
        read -r -p "     Download missing models now? (y/N): " DL_MODELS
        if [ "$DL_MODELS" = "y" ] || [ "$DL_MODELS" = "Y" ]; then
            bash scripts/download_models.sh
        fi
    fi
}

# ─── Step 9: Setup .env ───────────────────────────────────────────────────────
setup_env() {
    print_step "Step 9/10 — Setting up .env | إعداد ملف .env"

    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            cp .env.example .env
            print_info "Created .env from .env.example"
        else
            echo "GROQ_API_KEY=" > .env
            print_info "Created empty .env"
        fi
    fi

    if grep -q "GROQ_API_KEY=gsk_" .env 2>/dev/null; then
        print_success ".env has GROQ_API_KEY — online mode ready"
    else
        print_warning ".env: GROQ_API_KEY not set"
        echo ""
        echo -e "     ${YELLOW}To use online mode (Groq), add your API key:${NC}"
        echo -e "     ${BOLD}nano .env${NC}"
        echo -e "     ${BOLD}GROQ_API_KEY=gsk_your_key_here${NC}"
        echo ""
        read -r -p "     Enter GROQ_API_KEY now (or press Enter to skip): " API_KEY
        if [ -n "$API_KEY" ]; then
            # Replace or add GROQ_API_KEY
            if grep -q "GROQ_API_KEY" .env; then
                sed -i "s|GROQ_API_KEY=.*|GROQ_API_KEY=$API_KEY|" .env
            else
                echo "GROQ_API_KEY=$API_KEY" >> .env
            fi
            print_success "GROQ_API_KEY saved to .env"
        else
            print_info "Skipped — app will run in offline mode only"
        fi
    fi
}

# ─── Step 10: Run Tests ───────────────────────────────────────────────────────
run_tests() {
    print_step "Step 10/10 — Running tests | تشغيل الاختبارات"

    if QT_QPA_PLATFORM=offscreen venv/bin/python -m pytest tests/ -q --tb=line --timeout=180 2>&1; then
        print_success "All tests passed!"
    else
        print_warning "Some tests failed — check output above"
        print_info "This may be OK if models are missing or hardware not connected"
    fi
}

# ─── Final Summary ────────────────────────────────────────────────────────────
final_summary() {
    echo ""
    echo -e "${BOLD}${BLUE}══════════════════════════════════════════════════${NC}"
    echo -e "${BOLD}${GREEN}  ✅ Setup Complete! | اكتمل الإعداد!${NC}"
    echo -e "${BOLD}${BLUE}══════════════════════════════════════════════════${NC}"
    echo ""
    echo -e "  ${BOLD}To launch the app:${NC}"
    echo -e "  ${CYAN}source venv/bin/activate${NC}"
    echo -e "  ${CYAN}python main.py${NC}"
    echo ""
    echo -e "  ${BOLD}⚠️  ALSA settings (reset after reboot):${NC}"
    echo -e "  ${YELLOW}amixer -c 2 sset 'Auto Gain Control' off${NC}"
    echo -e "  ${YELLOW}amixer -c 2 sset 'Mic' capture 100%${NC}"
    echo -e "  ${YELLOW}sudo alsactl store${NC}"
    echo ""
    echo -e "  ${BOLD}Startup time:${NC} ~60-90 seconds (first run loads models)"
    echo ""
}

# ─── Dry-run support ──────────────────────────────────────────────────────────
if [ "$1" = "--dry-run" ]; then
    echo "Dry-run mode: syntax OK, no changes made."
    exit 0
fi

# ─── Main ─────────────────────────────────────────────────────────────────────
main() {
    print_header
    check_prerequisites
    check_power
    check_internet
    detect_python
    install_system_deps
    create_venv
    install_pip_groups
    verify_models
    setup_env
    run_tests
    final_summary
}

main "$@"
