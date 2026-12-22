# Dependencies

zASR-WhisperCPP separates the light control process from the worker environment. The control process uses only the Python standard library plus the vendored LingoFuse runtime; the worker also uses only the Python standard library because inference runs in the external `whisper-cli` process.

## Control process and tools

- Python 3.10 or newer (verified with Python 3.14.7 on Windows x64).
- Standard library modules only for `asr_lf_service.py`, `src/zasr/`, `serve_web_demo.py`, and `transcribe_files.py`.
- Vendored `vendor/lingofuse` Python binding (MIT) for LingoFuse IPC.
- Optional for the WebUI and batch demos: `requirements/service.txt` installs `flask>=3.0`, `requests>=2.31`, and `modelscope>=1.20.0`. Verified versions on the control Python were Flask 3.1.3, requests 2.34.2, and modelscope 1.40.3.
- Optional for demos on Windows: the four native DLLs in `deploy/` (`LingoFuse64.dll`, `z_ipc_64.dll`, `mimalloc64.dll`, `mimalloc-redirect.dll`). They are not committed to Git; run `scripts/fetch_runtime.ps1 -Source "<lingofuse>\Binary"`.

## Worker environment

Create the worker virtual environment at `<data-root>/envs/whispercpp` (Windows) or `<data-root>/envs/whispercpp` (Linux/macOS). This release verified:

- Python 3.12.10
- No required third-party Python packages; `requirements/model.txt` contains comments only
- Optional `soundfile` for duration metadata only; not required for decoding because whisper.cpp decodes audio internally

The actual inference runtime is native `whisper.cpp`:

- `whisper-cli.exe` 1.9.6-dev, commit `45acbbae461c975622bdb6093176b6ddabd1b9ff`
- Built on Windows x64 with CMake, Visual Studio 2022, and `-DCMAKE_BUILD_TYPE=Release`, target `whisper-cli`
- Files copied to `<data-root>/runtime/whispercpp/`: `whisper-cli.exe`, `whisper.dll`, `ggml.dll`, `ggml-base.dll`, `ggml-cpu.dll`
- CPU inference only, 16 threads, beam size 5; GGML f16 model at `<data-root>/models/whisper-large-v3-turbo-ggml/ggml-model.bin`

No PyTorch, no CUDA toolkit, no onnxruntime, and no speech package in Python are required. Model files are downloaded separately by `scripts/download_models.py`.

### Windows installation

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
python -m venv "$env:ASR_LAB_ROOT\envs\whispercpp"
& "$env:ASR_LAB_ROOT\envs\whispercpp\Scripts\python.exe" -m pip install --upgrade pip
& "$env:ASR_LAB_ROOT\envs\whispercpp\Scripts\python.exe" -m pip install -r requirements\model.txt
```

### Linux / macOS installation

```bash
export ASR_LAB_ROOT="<path-to-data-root>"
python3 -m venv "$ASR_LAB_ROOT/envs/whispercpp"
"$ASR_LAB_ROOT/envs/whispercpp/bin/python" -m pip install --upgrade pip
"$ASR_LAB_ROOT/envs/whispercpp/bin/python" -m pip install -r requirements/model.txt
```

The service reads the worker interpreter path from `config/service.json` as `${ASR_LAB_ROOT}/envs/whispercpp/Scripts/python.exe` and falls back to `${ASR_LAB_ROOT}/envs/whispercpp/bin/python` on Unix-like systems. The worker is started lazily on the first transcription request; worker startup timeout is 120 seconds and per-call timeout is 300 seconds in `config/service.json`.

## Audio decoding

- whisper.cpp's built-in miniaudio backend decodes WAV, MP3, FLAC, and OGG directly. No Python decoder or resampler is involved.
- The control service checks the file extension, existence, non-empty size, and the 256 MB limit before launching the worker. Allowed extensions are `.wav`, `.mp3`, `.flac`, `.m4a`, `.ogg`, `.opus`, `.aac`, `.wma`, `.webm`; WAV, MP3, FLAC, and OGG are the supported inputs in this release. M4A/AAC/WMA/WebM may fail because miniaudio cannot decode every container/codec combination.
- `duration_s`, `sample_rate`, and `channels` are read from the decoded audio metadata when available; if optional `soundfile` is absent, duration falls back to the last segment end reported by whisper-cli.

## Offline behavior

After the model directory, runtime directory, and worker virtual environment are present, transcription uses no network. The downloader contacts ModelScope (or the HTTPS fallback) only when populating or checking missing model files. The WebUI proxy and HTTP Bridge bind to localhost by default; the WebUI server binds `0.0.0.0` for phone access on the same LAN.

## Troubleshooting

- **`MODEL_MISSING` or `MODEL_INCOMPLETE`:** run `download_models.py --check --hash --target <model-dir>` and download the missing file. Confirm the folder is `<ASR_LAB_ROOT>/models/whisper-large-v3-turbo-ggml` with a non-empty `ggml-model.bin`.
- **Worker fails to start:** confirm `<ASR_LAB_ROOT>/envs/whispercpp/Scripts/python.exe` (Windows) or `bin/python` (Unix) exists, and that `whisper-cli.exe` plus its DLLs are in `<ASR_LAB_ROOT>/runtime/whispercpp/`.
- **`whisper-cli` cannot start or reports missing DLLs:** keep `whisper.dll`, `ggml.dll`, `ggml-base.dll`, and `ggml-cpu.dll` beside `whisper-cli.exe`. Do not mix binaries from different whisper.cpp builds.
- **`AUDIO_UNSUPPORTED` / decode failure:** convert to 16 kHz mono WAV or MP3 and retry.
- **Slow first result:** expected. Every `asr.transcribe` launches a fresh `whisper-cli` process and loads the 1.6 GB f16 model; the bundled 5.6-second clip takes about 10 seconds on the validation CPU.
- **`itn` is always false:** expected. Whisper generates punctuation but has no separate ITN stage; `use_itn` is accepted for API compatibility only.
- **`confidence` is 0.0:** the clip produced no non-special Whisper tokens; check audio length and whether speech is present.
- **Bridge connection errors in WebUI/batch:** start the bridge on `http://127.0.0.1:8082` and ensure the service and bridge run on the same machine, because `audio_path` is a local path.
- **Language probability is 0.0 when passing `language=zh`:** expected. whisper-cli reports `language_probability: null` when the language is forced; the service normalizes that to 0.0. Use `language=auto` to get a detected language and probability.

## Python compile checks

All Python entry points, worker modules, and scripts compile with `python -m py_compile`. Shell helpers are checked with `bash -n`; Linux/macOS runtime execution was not validated in this release and is described in `PLATFORM_COMPATIBILITY.md`.