"""Text processing utilities — Arabic reshaping and language detection."""

from __future__ import annotations


def reshape_arabic(text: str) -> str:
    """Reshape and apply bidi reordering to Arabic text for correct PySide6 display.

    Args:
        text: Raw Arabic string.

    Returns:
        Reshaped + reordered string ready for Qt rendering.
    """
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display

        reshaped = arabic_reshaper.reshape(text)
        return get_display(reshaped)
    except ImportError:
        return text


def detect_language(text: str) -> str:
    """Detect whether text is primarily Arabic or English.

    Args:
        text: Input string.

    Returns:
        'ar' if more than 30% of alpha characters are Arabic, else 'en'.
    """
    if not text:
        return "en"

    arabic_chars = sum(1 for c in text if "؀" <= c <= "ۿ")
    alpha_chars = sum(1 for c in text if c.isalpha())

    if alpha_chars == 0:
        return "en"

    return "ar" if (arabic_chars / alpha_chars) > 0.3 else "en"
