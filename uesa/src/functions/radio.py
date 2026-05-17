"""
uESA — Radio / SDR Functions

Detects connected SDR hardware and provides a minimal tuning/monitoring interface.
Acts as the tool backend for the `get_radio_status`, `tune_radio`, and
`scan_emergency_frequencies` function calls.

## What is implemented
- Hardware detection: SoapySDR (broadest compatibility), then pyrtlsdr (RTL-SDR),
  then rtl_test subprocess probe.
- Frequency registry: known emergency/broadcast frequencies per population.
- tune_radio(): marks the device as tuned and returns metadata. Lays the groundwork
  for the signal pipeline below.
- scan_emergency_frequencies(): returns the relevant frequency list for the population.

## Roadmap (not yet implemented)
The full signal pipeline once hardware is confirmed present:

  SDR hardware
      └─ SoapySDR / pyrtlsdr  →  raw IQ samples (numpy complex64)
          └─ GNU Radio or liquid-dsp  →  demodulate (FM/AM/P25/DMR/TETRA)
              ├─ Voice channel  →  rtl_fm / GNURadio → PCM audio
              │       └─ OpenAI Whisper (local, whisper.cpp)  →  transcript text
              │               └─ uESA LLM  →  classify / alert / summarize
              └─ Digital channel  →  multimon-ng / gr-op25 / DSD / direwolf (APRS)
                      └─ decoded text / packets  →  uESA LLM  →  route / log

  Key libraries to add when implementing the pipeline:
    gnuradio, gr-osmosdr, pyrtlsdr, SoapySDR
    multimon-ng (system), whisper / whisper.cpp
    numpy, scipy, soundfile, librosa

  See: https://wiki.gnuradio.org/index.php/Tutorials
"""

import json
import subprocess
from typing import Optional

# ── Emergency / broadcast frequencies by population ────────────────────────────
EMERGENCY_FREQS: dict[str, list[dict]] = {
    "israel": [
        {"freq_mhz": 103.6, "label": "Kan Bet — Home Front Command broadcast (כאן ב')", "mode": "FM", "priority": 1},
        {"freq_mhz": 100.0, "label": "Kan Aleph — national news (כאן א')", "mode": "FM", "priority": 2},
        {"freq_mhz": 156.8, "label": "Marine distress — VHF CH 16", "mode": "FM", "priority": 3},
        {"freq_mhz": 121.5, "label": "Aviation distress — VHF", "mode": "AM", "priority": 3},
    ],
    "iran": [
        {"freq_mhz": 103.5, "label": "Radio Iran — رادیو ایران (state emergency broadcast)", "mode": "FM", "priority": 1},
        {"freq_mhz": 97.6,  "label": "Radio Payam — رادیو پیام", "mode": "FM", "priority": 2},
        {"freq_mhz": 156.8, "label": "Marine distress — VHF CH 16", "mode": "FM", "priority": 3},
        {"freq_mhz": 121.5, "label": "Aviation distress — VHF", "mode": "AM", "priority": 3},
    ],
    "universal": [
        {"freq_mhz": 156.8, "label": "Marine distress — VHF CH 16 (international)", "mode": "FM", "priority": 1},
        {"freq_mhz": 121.5, "label": "Aviation distress — VHF (international)", "mode": "AM", "priority": 1},
        {"freq_mhz": 243.0, "label": "Military aircraft distress — UHF (NATO)", "mode": "AM", "priority": 2},
        {"freq_mhz": 162.4, "label": "NOAA Weather Radio (US/Canada)", "mode": "FM", "priority": 2},
    ],
}

# In-memory tune state (single session, no persistence needed for demo)
_current_tune: Optional[dict] = None


# ── Hardware detection ─────────────────────────────────────────────────────────

def detect_sdr_hardware() -> dict:
    """
    Try to detect connected SDR hardware.
    Probe order: SoapySDR → pyrtlsdr → rtl_test subprocess.
    Returns a dict with `detected: bool` and device info if found.
    """
    # 1. SoapySDR (works with RTL-SDR, HackRF, LimeSDR, USRP, …)
    try:
        import SoapySDR  # type: ignore
        devs = SoapySDR.Device.enumerate()
        if devs:
            dev = devs[0]
            return {
                "detected": True,
                "library": "SoapySDR",
                "driver": dev.get("driver", "unknown"),
                "label": dev.get("label", str(dict(dev))),
                "device_count": len(devs),
            }
        return {"detected": False, "library": "SoapySDR", "message": "SoapySDR installed but no devices enumerated."}
    except ImportError:
        pass
    except Exception as e:
        pass  # SoapySDR present but probe failed; fall through

    # 2. pyrtlsdr (RTL-SDR dongles only)
    try:
        import rtlsdr  # type: ignore
        sdr = rtlsdr.RtlSdr()
        info = {
            "detected": True,
            "library": "pyrtlsdr",
            "driver": "RTL-SDR",
            "label": f"RTL-SDR dongle (index 0)",
            "tuner_type": getattr(sdr, "tuner_type", "unknown"),
        }
        sdr.close()
        return info
    except ImportError:
        pass
    except Exception:
        pass

    # 3. rtl_test binary (system install, no Python binding needed)
    try:
        result = subprocess.run(
            ["rtl_test", "-t"], capture_output=True, text=True, timeout=4
        )
        combined = result.stdout + result.stderr
        if "Found" in combined:
            return {
                "detected": True,
                "library": "rtl-sdr (system binary)",
                "driver": "RTL-SDR",
                "label": "RTL-SDR (detected via rtl_test)",
            }
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    return {
        "detected": False,
        "message": (
            "No SDR hardware detected. "
            "To enable radio monitoring, connect an RTL-SDR dongle (≈$25) or compatible device "
            "and install: pip install pyrtlsdr SoapySDR"
        ),
    }


# ── Tool functions (called by the orchestrator / notebook dispatcher) ──────────

def get_radio_status() -> dict:
    """Return hardware status and current tune state."""
    hw = detect_sdr_hardware()
    result: dict = {"hardware": hw}
    if _current_tune:
        result["current_tune"] = _current_tune
    else:
        result["current_tune"] = None
    return result


def tune_radio(frequency_mhz: float, mode: str = "FM", population: str = "universal") -> dict:
    """
    Tune the connected SDR to a frequency.

    In the current implementation this sets internal state and returns metadata.
    Full demodulation + STT is on the roadmap (see module docstring).
    """
    global _current_tune
    hw = detect_sdr_hardware()
    if not hw["detected"]:
        return {
            "success": False,
            "reason": "No SDR hardware detected.",
            "hardware": hw,
            "suggestion": "Connect an RTL-SDR dongle to enable live radio monitoring.",
        }

    _current_tune = {"frequency_mhz": frequency_mhz, "mode": mode.upper()}

    # Check if this is a known emergency / broadcast frequency
    known_label = None
    for freq_entry in EMERGENCY_FREQS.get(population, []) + EMERGENCY_FREQS["universal"]:
        if abs(freq_entry["freq_mhz"] - frequency_mhz) < 0.15:
            known_label = freq_entry["label"]
            break

    return {
        "success": True,
        "frequency_mhz": frequency_mhz,
        "mode": mode.upper(),
        "hardware": hw.get("label", hw.get("driver", "SDR")),
        "known_channel": known_label,
        "status": "Tuned.",
        "roadmap_note": (
            "Full pipeline (demodulation → VAD → Whisper STT → alert extraction) "
            "is on the development roadmap. See src/functions/radio.py for architecture."
        ),
    }


def scan_emergency_frequencies(population: str = "universal") -> dict:
    """Return the known emergency frequencies for a population, with hardware status."""
    pop_freqs = EMERGENCY_FREQS.get(population, EMERGENCY_FREQS["universal"])
    universal_freqs = EMERGENCY_FREQS["universal"]
    # Merge, deduplicate by freq
    seen: set[float] = set()
    merged = []
    for f in pop_freqs + universal_freqs:
        if f["freq_mhz"] not in seen:
            seen.add(f["freq_mhz"])
            merged.append(f)
    merged.sort(key=lambda x: x["priority"])

    hw = detect_sdr_hardware()
    return {
        "population": population,
        "hardware_available": hw["detected"],
        "hardware": hw.get("label", hw.get("message", "not detected")),
        "emergency_frequencies": merged,
        "roadmap": {
            "next_step": "auto-scan these frequencies with VAD trigger",
            "pipeline": "RTL-SDR → FM demodulate → Whisper (local) → keyword alert (Mayday / Tzeva Adom / آژیر)",
            "libraries": "SoapySDR / pyrtlsdr, GNU Radio or rtl_fm, openai-whisper or whisper.cpp, multimon-ng",
            "digital_modes": "P25, DMR, TETRA, APRS (direwolf) — decode with gr-op25 / DSD / multimon-ng",
        },
    }


# ── JSON wrappers used by the notebook tool dispatcher ────────────────────────

def get_radio_status_json() -> str:
    return json.dumps(get_radio_status())


def tune_radio_json(frequency_mhz: float, mode: str = "FM", population: str = "universal") -> str:
    return json.dumps(tune_radio(frequency_mhz, mode, population))


def scan_emergency_frequencies_json(population: str = "universal") -> str:
    return json.dumps(scan_emergency_frequencies(population))
