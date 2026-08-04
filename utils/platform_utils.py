"""Platform detection and audio device discovery utilities."""

import os
import sys
from typing import Optional

_IS_PI: Optional[bool] = None


def is_raspberry_pi() -> bool:
    """Return True if running on a Raspberry Pi."""
    global _IS_PI
    if _IS_PI is not None:
        return _IS_PI

    if sys.platform != "linux":
        _IS_PI = False
        return _IS_PI

    try:
        with open("/proc/device-tree/model", "r") as f:
            model = f.read()
        _IS_PI = "Raspberry Pi" in model
    except (FileNotFoundError, PermissionError):
        _IS_PI = False

    return _IS_PI


def get_platform_name() -> str:
    """Return a human-readable platform identifier."""
    if is_raspberry_pi():
        return "Raspberry Pi"
    return f"{sys.platform} ({os.uname().machine})" if hasattr(os, "uname") else sys.platform


def discover_audio_devices() -> dict:
    """Query sounddevice for available input/output devices.

    Returns:
        Dict with keys 'input_devices', 'output_devices', 'default_input', 'default_output'.
        Falls back to empty structure if sounddevice is unavailable.
    """
    try:
        import sounddevice as sd

        devices = sd.query_devices()
        default_in = sd.default.device[0]
        default_out = sd.default.device[1]

        input_devices = [
            {"index": i, "name": d["name"], "max_input_channels": d["max_input_channels"]}
            for i, d in enumerate(devices)
            if d["max_input_channels"] > 0
        ]
        output_devices = [
            {"index": i, "name": d["name"], "max_output_channels": d["max_output_channels"]}
            for i, d in enumerate(devices)
            if d["max_output_channels"] > 0
        ]

        return {
            "input_devices": input_devices,
            "output_devices": output_devices,
            "default_input": default_in,
            "default_output": default_out,
        }
    except Exception as exc:
        return {
            "input_devices": [],
            "output_devices": [],
            "default_input": None,
            "default_output": None,
            "error": str(exc),
        }


def get_recommended_mic_index() -> Optional[int]:
    """Return the recommended microphone device index for the current platform.

    On Raspberry Pi: prefers ALSA card 2 (USB PnP Sound Device).
    Falls back to sounddevice's default input when no USB mic is explicitly found.
    On Ubuntu/desktop: returns None (use system default).
    """
    if not is_raspberry_pi():
        return None

    devices = discover_audio_devices()
    for dev in devices.get("input_devices", []):
        if "card 2" in dev["name"].lower() or "usb" in dev["name"].lower():
            return dev["index"]

    # Fallback: use the sounddevice-reported default input
    default = devices.get("default_input")
    if isinstance(default, int) and default >= 0:
        return default
    return None


def get_recommended_speaker_index() -> Optional[int]:
    """Return the recommended speaker device index for the current platform.

    On Raspberry Pi: prefers USB sound card output (same card as mic).
    On Ubuntu/desktop: returns None (use system default).
    """
    if not is_raspberry_pi():
        return None

    devices = discover_audio_devices()
    for dev in devices.get("output_devices", []):
        if "card 2" in dev["name"].lower() or "usb" in dev["name"].lower():
            return dev["index"]

    default = devices.get("default_output")
    if isinstance(default, int) and default >= 0:
        return default
    return None
