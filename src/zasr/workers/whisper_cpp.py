# -*- coding: utf-8 -*-
"""Whisper large-v3-turbo GGML adapter (whisper.cpp backend, offline local weights).

Each transcription launches the local ``whisper-cli.exe`` subprocess against
``ggml-model.bin`` and parses its full JSON output (``-ojf``).  whisper.cpp
handles MP3/WAV/FLAC/OGG decoding internally through miniaudio/mini libraries,
so the worker itself only needs the Python standard library (``soundfile`` is
used for richer metadata when present in the selected Python environment).

Upstream runtime: https://github.com/ggml-org/whisper.cpp
Upstream weights:  ggml-large-v3-turbo.bin (OpenAI Whisper large-v3-turbo, MIT)
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave

_state = {}

MODEL_ID = "whisper-large-v3-turbo-ggml"
DEFAULT_LANGS = [
    "auto",
    "af","am","ar","as","az","ba","be","bg","bn","bo","br","bs","ca","cs","cy","da","de","el","en","es","et","eu","fa","fi","fo","fr","gl","gu","ha","haw","he","hi","hr","ht","hu","hy","id","is","it","ja","jw","ka","kk","km","kn","ko","la","lb","ln","lo","lt","lv","mg","mi","mk","ml","mn","mr","ms","mt","my","ne","nl","nn","no","oc","pa","pl","ps","pt","ro","ru","sa","sd","si","sk","sl","sn","so","sq","sr","su","sv","sw","ta","te","tg","th","tk","tl","tr","tt","uk","ur","uz","vi","yi","yo","zh","yue",
]
_CJK_SPACE_RE = re.compile(r"(?<=[\u3400-\u4DBF\u4E00-\u9FFF])\s+(?=[\u3400-\u4DBF\u4E00-\u9FFF])")
_SPECIAL_TOKEN_RE = re.compile(r"^\[_.*_\]$")


def _audio_meta(path: str):
    """Return (duration_s, sample_rate, channels) using optional local decoders."""
    try:
        import soundfile as sf  # noqa: WPS433

        info = sf.info(path)
        return float(info.duration), int(info.samplerate), int(info.channels or 1)
    except Exception:  # noqa: BLE001
        pass
    try:
        with wave.open(path, "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate() or 1
            return frames / float(rate), int(rate), int(wf.getnchannels())
    except Exception:  # noqa: BLE001
        pass
    return 0.0, 0, 0


def _normalise_lang(value: str) -> str:
    raw = str(value or "").strip().lower().strip("<>|")
    if raw in ("", "detect", "auto-detect", "none"):
        return "auto"
    return raw


def _normalise_text(value: str) -> str:
    """Join accidental spaces between adjacent CJK characters only."""
    text = re.sub(r"\s+", " ", str(value or "").strip())
    return _CJK_SPACE_RE.sub("", text)


def _run_version(exe: str) -> str:
    try:
        cp = subprocess.run(
            [exe, "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=15,
            creationflags=(getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0),
        )
        out = cp.stdout.decode("utf-8", "replace").strip()
        return out.splitlines()[-1].strip() if out else ""
    except Exception:  # noqa: BLE001
        return ""


def init(spec, cfg):
    model_dir = spec.get("model_dir") or ""
    if not model_dir or not os.path.isdir(model_dir):
        raise FileNotFoundError("whisper.cpp model directory not found: %s" % model_dir)
    model_file = spec.get("model_file") or os.path.join(model_dir, "ggml-model.bin")
    model_file = os.path.abspath(model_file)
    if not os.path.isfile(model_file):
        raise FileNotFoundError("whisper.cpp GGML model file not found: %s" % model_file)
    exe = spec.get("executable") or ""
    if not exe:
        exe = os.path.join(os.path.dirname(model_dir), "runtime", "whispercpp", "whisper-cli.exe")
    exe = os.path.abspath(exe)
    if not os.path.isfile(exe):
        raise FileNotFoundError("whisper-cli executable not found: %s" % exe)

    version_text = _run_version(exe)
    version = "unknown"
    m = re.search(r"version:\s*([^\s]+)", version_text)
    if m:
        version = m.group(1)

    t0 = time.time()
    head = b""
    try:
        with open(model_file, "rb") as fh:
            head = fh.read(4)
    except Exception:  # noqa: BLE001
        head = b""
    ftype = "f16" if head[:4] == b"lmgg" else "ggml"
    languages = spec.get("languages") or list(DEFAULT_LANGS)
    if not isinstance(languages, list) or not languages:
        languages = list(DEFAULT_LANGS)
    threads = int(os.environ.get("ASR_THREADS") or spec.get("threads") or 4)
    beam_size = int(spec.get("beam_size") or 5)
    _state.update(
        {
            "model_file": model_file,
            "model_dir": os.path.abspath(model_dir),
            "executable": exe,
            "device": "cpu",
            "compute_type": ftype,
            "model_id": MODEL_ID,
            "languages": list(languages),
            "runtime_version": version,
            "threads": threads,
            "beam_size": beam_size,
            "load_s": round(time.time() - t0, 3),
        }
    )
    return {
        "model_id": MODEL_ID,
        "backend": "whisper.cpp whisper-cli subprocess (-ojf JSON output)",
        "upstream_model": "ggml-large-v3-turbo.bin (OpenAI Whisper large-v3-turbo converted to GGML)",
        "runtime": "whisper.cpp %s" % version,
        "runtime_python": sys.version.split()[0],
        "device": "cpu",
        "compute_type": ftype,
        "threads": threads,
        "beam_size": beam_size,
        "languages": list(languages),
        "features": ["multilingual", "speech-translation-free", "language-id", "segment-timestamps", "offline", "punctuated-output"],
        "load_s": _state["load_s"],
        "notes": (
            "Offline whisper.cpp GGML f16 large-v3-turbo weights executed on CPU via the native "
            "whisper-cli executable. Audio decoding is handled by whisper.cpp (WAV/MP3/FLAC/OGG). "
            "Whisper emits its own punctuation and casing; there is no separate ITN hook, so use_itn "
            "is accepted for API compatibility only. Model loading occurs per CLI invocation."
        ),
    }


def info():
    return {
        "model_id": _state.get("model_id", MODEL_ID),
        "device": _state.get("device", "cpu"),
        "compute_type": _state.get("compute_type", "f16"),
        "languages": list(_state.get("languages") or []),
    }


def transcribe(q):
    exe = _state.get("executable")
    model_file = _state.get("model_file")
    if not exe or not model_file:
        raise RuntimeError("whisper.cpp worker is not initialised")
    audio_path = os.path.abspath(str(q.get("audio_path") or ""))
    if not os.path.isfile(audio_path):
        raise FileNotFoundError("audio file not found: %s" % audio_path)

    language = _normalise_lang(q.get("language") or "auto")
    allowed = _state.get("languages") or list(DEFAULT_LANGS)
    if allowed and language not in allowed:
        raise ValueError("language %r is not supported (choose from: %s)" % (language, ", ".join(allowed)))
    use_itn = bool(q.get("use_itn", True))
    context = str(q.get("context") or "").strip()[:2000]
    hotwords = str(q.get("hotwords") or "").strip()[:500]
    prompt = context or hotwords
    duration_s, src_sr, channels = _audio_meta(audio_path)

    tmp_dir = tempfile.mkdtemp(prefix="zasr_wcpp_")
    out_prefix = os.path.join(tmp_dir, "result")
    cmd = [
        exe,
        "-m", model_file,
        "-f", audio_path,
        "-l", language,
        "-t", str(int(_state.get("threads") or 4)),
        "-bs", str(int(_state.get("beam_size") or 5)),
        "-bo", str(int(_state.get("beam_size") or 5)),
        "-ojf",
        "-of", out_prefix,
        "-np",
        "-nt",
    ]
    if prompt:
        cmd.extend(["--prompt", prompt])
    t0 = time.perf_counter()
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    try:
        cp = subprocess.run(
            cmd,
            cwd=os.path.dirname(exe),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=int(float(q.get("timeout_s") or 300)),
            creationflags=creationflags,
        )
    except subprocess.TimeoutExpired:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise RuntimeError("whisper-cli timed out after %.0fs" % float(q.get("timeout_s") or 300))
    elapsed_s = time.perf_counter() - t0
    stdout = cp.stdout.decode("utf-8", "replace")
    stderr = cp.stderr.decode("utf-8", "replace")
    json_path = out_prefix + ".json"
    try:
        if cp.returncode != 0:
            tail = (stderr or stdout)[-1200:]
            raise RuntimeError("whisper-cli exited with code %s: %s" % (cp.returncode, tail))
        if not os.path.isfile(json_path):
            tail = (stderr or stdout)[-1200:]
            raise RuntimeError("whisper-cli produced no JSON output: %s" % tail)
        with open(json_path, "r", encoding="utf-8", errors="replace") as fh:
            obj = json.load(fh)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    raw_transcripts = obj.get("transcription") or []
    segments = []
    raw_parts = []
    probs = []
    max_end = 0.0
    for seg in raw_transcripts:
        seg_text = str(seg.get("text") or "")
        raw_parts.append(seg_text)
        offsets = seg.get("offsets") or {}
        start = float(offsets.get("from", 0)) / 1000.0
        end = float(offsets.get("to", 0)) / 1000.0
        if end > max_end:
            max_end = end
        for tok in seg.get("tokens") or []:
            t_text = str(tok.get("text") or "")
            p = tok.get("p")
            if not t_text or _SPECIAL_TOKEN_RE.match(t_text.strip()):
                continue
            if isinstance(p, (int, float)) and 0.0 <= float(p) <= 1.0:
                probs.append(float(p))
        if seg_text.strip():
            segments.append(
                {
                    "start": round(max(0.0, start), 3),
                    "end": round(max(start, end), 3),
                    "text": _normalise_text(seg_text),
                    "raw_text": seg_text.strip(),
                }
            )
    if duration_s <= 0.0:
        duration_s = max_end
    raw = "".join(raw_parts).strip()
    text = _normalise_text(raw)
    confidence = round(float(sum(probs) / len(probs)), 4) if probs else 0.0
    detected = str((obj.get("result") or {}).get("language") or "").strip().lower()
    probability = (obj.get("result") or {}).get("language_probability")
    try:
        probability = float(probability) if probability is not None else 0.0
    except Exception:  # noqa: BLE001
        probability = 0.0
    rtf = elapsed_s / duration_s if duration_s > 0 else 0.0
    return {
        "text": text,
        "raw_text": raw,
        "language": detected or (language if language != "auto" else ""),
        "requested_language": language,
        "language_probability": round(probability, 4),
        "confidence": confidence,
        "emotion": "",
        "event": "",
        "itn": False,
        "requested_itn": use_itn,
        "tags": [],
        "segments": segments,
        "duration_s": round(duration_s, 3),
        "sample_rate": int(src_sr or 0),
        "channels": int(channels or 0),
        "elapsed_s": round(elapsed_s, 3),
        "rtf": round(rtf, 4),
        "device": _state.get("device", "cpu"),
        "compute_type": _state.get("compute_type", "f16"),
        "audio_path": audio_path,
        "audio_bytes": os.path.getsize(audio_path),
    }
