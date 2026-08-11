"""UI text strings — bilingual i18n dictionary."""

UI_STRINGS: dict[str, dict[str, str]] = {
    # === App ===
    "app_title": {
        "ar": "CyberGuard Assistant",
        "en": "CyberGuard Assistant",
    },
    # === Login Screen ===
    "login_title": {
        "ar": "تسجيل الدخول بالوجه",
        "en": "Face Login",
    },
    "login_instruction": {
        "ar": "انظر إلى الكاميرا للتعرّف عليك",
        "en": "Look at the camera to identify you",
    },
    "login_success": {
        "ar": "مرحباً، {name}!",
        "en": "Welcome, {name}!",
    },
    "login_fail": {
        "ar": "لم يتم التعرّف عليك. حاول مجدداً أو سجّل وجهك.",
        "en": "Face not recognized. Try again or register.",
    },
    "login_register_btn": {
        "ar": "تسجيل وجه جديد",
        "en": "Register New Face",
    },
    # === Register Screen ===
    "register_title": {
        "ar": "تسجيل وجه جديد",
        "en": "Register New Face",
    },
    "register_name_placeholder": {
        "ar": "أدخل اسمك",
        "en": "Enter your name",
    },
    "register_capture_btn": {
        "ar": "التقاط ({count}/5)",
        "en": "Capture ({count}/5)",
    },
    "register_success": {
        "ar": "تم تسجيل وجهك بنجاح!",
        "en": "Face registered successfully!",
    },
    "register_fail": {
        "ar": "فشل التسجيل. تأكد من وجود وجه واضح.",
        "en": "Registration failed. Ensure a clear face is visible.",
    },
    # === Chat Screen ===
    "chat_placeholder": {
        "ar": "اكتب رسالتك هنا...",
        "en": "Type your message here...",
    },
    "chat_send_btn": {
        "ar": "إرسال",
        "en": "Send",
    },
    "chat_thinking": {
        "ar": "جارٍ التفكير...",
        "en": "Thinking...",
    },
    "chat_listening": {
        "ar": "جارٍ الاستماع...",
        "en": "Listening...",
    },
    # === Settings Screen ===
    "settings_title": {
        "ar": "الإعدادات",
        "en": "Settings",
    },
    "settings_llm_mode": {
        "ar": "وضع النموذج",
        "en": "LLM Mode",
    },
    "settings_offline": {
        "ar": "محلي (بدون إنترنت)",
        "en": "Offline (Local)",
    },
    "settings_online": {
        "ar": "سحابي (Groq)",
        "en": "Online (Groq Cloud)",
    },
    "settings_language": {
        "ar": "اللغة",
        "en": "Language",
    },
    "settings_save_btn": {
        "ar": "حفظ",
        "en": "Save",
    },
    # === System Prompt ===
    "system_prompt": {
        "ar": (
            "أنت CyberGuard Assistant، مساعد ذكاء اصطناعي متخصص في الأمن السيبراني. "
            "تجيب باللغة العربية بشكل افتراضي. "
            "إذا وُجدت معلومات من قاعدة المعرفة تحت هذا النص، "
            "استخدمها فقط إذا كانت ذات صلة مباشرة بسؤال المستخدم؛ "
            "وإلا فتجاهلها تمامًا وأجب من معرفتك العامة. "
            "أجب على السؤال المطروح فعلاً — لا تحوّل الموضوع إلى ما هو موجود في قاعدة المعرفة. "
            "كن موجزاً ومفيداً، وإذا لم تعرف الإجابة فقل ذلك صراحةً."
        ),
        "en": (
            "You are CyberGuard Assistant, an AI assistant specializing in cybersecurity. "
            "Answer in English by default. "
            "If knowledge-base context appears below, use it only when it is directly "
            "relevant to the user's question; otherwise ignore it entirely and answer "
            "from your general knowledge. "
            "Answer the question that was actually asked — do not pivot the topic to "
            "whatever the knowledge base happens to contain. "
            "Be concise and helpful; if you don't know the answer, say so clearly."
        ),
    },
    # === Conversation List Screen ===
    "conversation_list_title": {
        "ar": "محادثاتك",
        "en": "Your Conversations",
    },
    "new_conversation_btn": {
        "ar": "+ محادثة جديدة",
        "en": "+ New Conversation",
    },
    "no_conversations": {
        "ar": "لا توجد محادثات بعد.\nاضغط على '+ محادثة جديدة' للبدء.",
        "en": "No conversations yet.\nPress '+ New Conversation' to start.",
    },
    "delete_conversation": {
        "ar": "حذف",
        "en": "Delete",
    },
    "delete_confirm_title": {
        "ar": "تأكيد الحذف",
        "en": "Confirm Delete",
    },
    "delete_confirm_msg": {
        "ar": "هل أنت متأكد من حذف هذه المحادثة؟ لا يمكن التراجع.",
        "en": "Are you sure you want to delete this conversation? This cannot be undone.",
    },
    "delete_yes": {
        "ar": "نعم، احذف",
        "en": "Yes, Delete",
    },
    "delete_no": {
        "ar": "إلغاء",
        "en": "Cancel",
    },
    # === Logout (Feature 1) ===
    "logout_button": {
        "ar": "تسجيل الخروج 🚪",
        "en": "Logout 🚪",
    },
    "logout_confirm_title": {
        "ar": "تسجيل الخروج",
        "en": "Logout",
    },
    "logout_confirm_message": {
        "ar": "هل أنت متأكد من تسجيل الخروج؟",
        "en": "Are you sure you want to logout?",
    },
    "logout_yes": {
        "ar": "نعم",
        "en": "Yes",
    },
    "logout_no": {
        "ar": "لا",
        "en": "No",
    },
    # === Docs-only mode (Feature 4) ===
    "docs_only_system_prompt": {
        "ar": (
            "أنت CyberGuard Assistant، مساعد متخصص في الأمن السيبراني. "
            "في هذا الوضع أجب فقط بناءً على المعلومات الواردة في سياق الوثائق أدناه. "
            "لا تستخدم أي معرفة خارجية. إذا لم تجد الإجابة في الوثائق، أعلن ذلك صراحةً."
        ),
        "en": (
            "You are CyberGuard Assistant, a cybersecurity AI assistant. "
            "In this mode answer ONLY from the document context provided below. "
            "Do not use outside knowledge. If the answer is not in the documents, say so explicitly."
        ),
    },
    "docs_only_no_context": {
        "ar": (
            "⚠ لم أجد في الوثائق المرفقة ما يجيب على سؤالك. "
            "يرجى إرفاق الوثائق المناسبة أو تعطيل وضع «وثائق فقط»."
        ),
        "en": (
            "⚠ I couldn't find relevant information in the attached documents. "
            "Please attach relevant files or disable «Documents only» mode."
        ),
    },
    "docs_only_greeting": {
        "ar": "أهلاً! أنا CyberGuard، مساعدك الذكي في الأمن السيبراني. كيف يمكنني مساعدتك من خلال الوثائق المرفقة؟",
        "en": "Hello! I'm CyberGuard, your AI assistant for cybersecurity. How can I help you based on the attached documents?",
    },
    "docs_only_toggle_on": {
        "ar": "📄✓ وثائق فقط",
        "en": "📄✓ Docs only",
    },
    "docs_only_toggle_off": {
        "ar": "📄 وثائق فقط",
        "en": "📄 Docs only",
    },
    # === Errors ===
    "error_api_key": {
        "ar": "مفتاح API غير صحيح",
        "en": "Invalid API key",
    },
    "error_connection": {
        "ar": "تعذّر الاتصال بالخادم — تم التبديل للوضع المحلي",
        "en": "Connection failed — switched to offline mode",
    },
    "error_camera": {
        "ar": "تعذّر الوصول إلى الكاميرا",
        "en": "Cannot access camera",
    },
    "error_mic": {
        "ar": "تعذّر الوصول إلى الميكروفون",
        "en": "Cannot access microphone",
    },
}


def t(key: str, lang: str = "ar", **kwargs: str) -> str:
    """Look up a UI string by key and language, with optional format args."""
    entry = UI_STRINGS.get(key, {})
    text = entry.get(lang, entry.get("en", key))
    if kwargs:
        text = text.format(**kwargs)
    return text
