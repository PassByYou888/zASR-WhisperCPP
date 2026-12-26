# zASR-WhisperCPP

> **Z-series open-source navigation**: this project is part of the Z-series open-source ecosystem. Project entry [zpascal.net/capability/asr-whispercpp.html](https://zpascal.net/capability/asr-whispercpp.html) · Capability and download overview [zpascal.net](https://zpascal.net/) · Desktop workbench [Z-Studio](https://zpascal.net/zstudio.html) · GitHub [@PassByYou888](https://github.com/PassByYou888) · Feedback [Issues](https://github.com/PassByYou888/zASR-WhisperCPP/issues)

> Chinese version: [README.md](README.md) | English version: [README_en.md](README_en.md)

**Standalone single-backend speech-to-text (ASR) project: Whisper large-v3-turbo GGML f16 through `whisper.cpp`, wrapped as a LingoFuse service with a Pascal client and CLI demo, a responsive WebUI and mobile web demo, and an audio-file batch transcription demo.**

zASR-WhisperCPP is the `whisper.cpp` entry in the zASR series. Each ASR backend is published as its own independent repository, and each repository loads one model backend offline from local weights. The naming rule is strict: `zTTS-<backend>` is used only for text-to-speech and `zASR-<backend>` is used only for speech-to-text.

This repository contains one backend, `whisper-large-v3-turbo-ggml`: the GGML f16 conversion of Whisper large-v3-turbo executed by the `whisper.cpp` command-line runtime. Weights are not committed to Git. They are downloaded separately from the ModelScope mirror `PassByYou888/whisper-large-v3-turbo-ggml`. The model is multilingual: `auto` plus 100 language codes (101 accepted values) are listed, including `zh`, `en`, `ja`, `ko`, and `yue`. The default language hint used by the demos is `zh`.

## Highlights

- **Single-model Python service:** `asr_lf_service.py` exposes LingoFuse App `ASR` on endpoint `ipc:asr` and registers one model, `whisper-large-v3-turbo-ggml`. The adapter lives in `src/zasr/workers/whisper_cpp.py`.
- **Offline whisper.cpp inference:** each transcription launches `whisper-cli.exe` from `<data-root>/runtime/whispercpp/` with `-m`, `-f`, `-l`, `-t 16`, `-bs 5`, `-bo 5`, `-ojf`, `-np`, and `-nt`, then parses the JSON output. No network is used during transcription.
- **CPU f16 with 16 threads:** `whisper.cpp` 1.9.6-dev runs on CPU with GGML f16 weights (`device=cpu`, `compute_type=f16`). No PyTorch or CUDA installation is required.
- **Built-in audio decoding:** whisper.cpp's miniaudio backend decodes WAV, MP3, FLAC, and OGG directly, so the worker needs only the Python standard library to invoke the runtime. `soundfile` is optional for duration metadata only.
- **Token confidence and segment timestamps:** `confidence` is the mean probability of non-special Whisper tokens, rounded to four decimals (0.9307 for the bundled Chinese clip). `segments` contain start/end times and text. Per-word timestamps are not exposed in this release.
- **Punctuation included, no separate ITN stage:** Whisper generates its own punctuation and casing. There is no separate inverse text normalization stage, so `use_itn` is accepted for API compatibility only; the response reports `itn: false` and echoes `requested_itn`.
- **No emotion or event tags:** `emotion` and `event` are empty strings and `tags` is an empty list, keeping the same response schema as the other zASR backends.
- **Standalone model downloader:** `scripts/download_models.py` downloads the single 1.6 GB GGML weight file from ModelScope with resume support, verifies the exact byte size, and verifies SHA-256 with `--check --hash`.
- **Pascal client and CLI demo (1700):** `clients/pascal/` contains the shared ASR client units; `demos/pascal/_1700_ZASR_WhisperCPP_CLI/zasr_demo_cli.lpr` is a one-backend 10-check self-test that builds with FPC 3.2.2 and is written to stay Delphi-compatible.
- **Responsive WebUI and mobile web demo (1701):** upload an audio clip or use the built-in Chinese sample from a desktop or mobile browser. Requests go through the LingoFuse HTTP Bridge (`POST /ASR/asr.transcribe`), then to the resident `ipc:asr` service.
- **Audio-file batch demo (1702):** transcribe one file or a folder of audio files and write `batch_report.json` and `batch_report.md`.
- **Native prompt pass-through:** `asr.transcribe` accepts optional `context` (up to 2000 characters, `prompt` alias) and `hotwords` (up to 500 characters or a string array). The worker appends `--prompt <text>` to `whisper-cli.exe` when either value is non-empty, preferring `context` over `hotwords`. The response echoes `requested_context`, `requested_context_chars`, and `requested_hotwords`.
- **Per-call model loading:** each `asr.transcribe` starts a fresh `whisper-cli` process and loads the f16 model from local disk. The bundled 5.6-second clip takes about 9.7 to 10.5 seconds of inference on the validation CPU, so RTF is about 1.7 to 1.9. This is the cost of stateless process isolation rather than a resident in-memory model.

## Verified results in this release

- **Model verification:** `scripts/download_models.py --check --hash` reports `ok: true`, `hash_checked: true`, 1 of 1 files present, total 1,624,555,275 bytes, `missing: []`, and `bad: []`. Evidence: `source-data/demo/model_check_20261223.json`.
- **One-shot service self-test on CPU with the Chinese sample:** `ok: true`; the 5.622-second clip produced `开放时间早上九点至下午五点` in 10.141 seconds (RTF 1.8039, device `cpu`, compute type `f16`, mean token confidence 0.9307, language `zh`) on a fresh process. Evidence: `source-data/demo/selftest_cpu_zh_20261223.json`.
- **Pascal CLI on Windows x64 CPU:** `RESULT: 10/10 PASS`, exit code 0. The Chinese sample was transcribed in 9.75 seconds (RTF 1.734, device `cpu`, `lang=zh`, `compute_type=f16`). Evidence: `source-data/demo/_1700_ZASR_WhisperCPP_CLI_result_cpu.json` and `_1700_ZASR_WhisperCPP_CLI_run_cpu.log`.
- **WebUI through the HTTP Bridge on CPU:** the built-in Chinese sample transcribed through the desktop and mobile layouts in 10.5 seconds processing (RTF 1.876, mean token confidence 93.1%). Both returned `开放时间早上九点至下午五点`. Screenshots are at the end of this README.
- **File-batch demo on CPU:** 1 of 1 files succeeded (`zh.mp3`); 5.62 seconds of audio took 10.52 seconds of inference (RTF 1.871, wall 11.30 seconds). Evidence: `source-data/demo/batch_cpu_20261223.json`, `.md`, and `.log`.

## CPU and GPU

- **CPU:** validated path. The runtime is `whisper-cli.exe` from `whisper.cpp` 1.9.6-dev, commit `45acbbae461c975622bdb6093176b6ddabd1b9ff`, built for Windows x64 with CMake and Visual Studio 2022. Weights are GGML f16; inference uses 16 threads and beam size 5 on the validation machine. A fresh `whisper-cli` process loads the model for every call.
- **GPU:** not supported by this release. `ASR_PROVIDER` and config `provider` do not add a CUDA path, and only the CPU runtime was built and verified.
- **Output traits:** Whisper returns natural punctuated text in the requested language and auto-detects language when `language` is `auto`. `raw_text` preserves the concatenated Whisper segment text; `text` normalizes whitespace and removes accidental spaces only between adjacent CJK characters. Segment start/end times come from whisper.cpp millisecond offsets. Mean confidence is computed from token probabilities.

## Python dependencies

The project separates the light control process from the worker environment. In this backend the worker uses only the Python standard library because inference is performed by `whisper-cli.exe`.

1. **Control service and tools:** `asr_lf_service.py`, `src/zasr/`, `serve_web_demo.py`, and `transcribe_files.py` use only the Python standard library plus the vendored `vendor/lingofuse` Python binding. Python 3.10 or newer is recommended; this release used Python 3.14.7 for the control process.
2. **Worker environment:** `src/zasr/workers/whisper_cpp.py` runs in `<data-root>/envs/whispercpp`. It has no required PyPI dependencies. Python 3.12.10 was used in the validation run. `requirements/model.txt` contains comments only; an optional `soundfile` install can read duration metadata when present, otherwise duration comes from whisper.cpp output.
3. **HTTP Bridge and optional downloader helpers:** `vendor/lingofuse/bridge.py` needs Flask. Install `requirements/service.txt` into the control Python when you want the WebUI or batch demo: it contains `flask>=3.0`, `requests>=2.31`, and `modelscope>=1.20.0`. `requests` and `modelscope` are optional for the downloader because it can fall back to standard-library HTTPS.

### Install the worker on Windows

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
python -m venv "$env:ASR_LAB_ROOT\envs\whispercpp"
& "$env:ASR_LAB_ROOT\envs\whispercpp\Scripts\python.exe" -m pip install --upgrade pip
& "$env:ASR_LAB_ROOT\envs\whispercpp\Scripts\python.exe" -m pip install -r requirements\model.txt
```

### Install the worker on Linux or macOS

```bash
export ASR_LAB_ROOT="<path-to-data-root>"
python3 -m venv "$ASR_LAB_ROOT/envs/whispercpp"
"$ASR_LAB_ROOT/envs/whispercpp/bin/python" -m pip install --upgrade pip
"$ASR_LAB_ROOT/envs/whispercpp/bin/python" -m pip install -r requirements/model.txt
```

The service resolves the worker interpreter from `config/service.json` (`${ASR_LAB_ROOT}/envs/whispercpp/Scripts/python.exe`) and falls back to the Linux path `${ASR_LAB_ROOT}/envs/whispercpp/bin/python` when the Windows path does not exist. Full dependency notes and troubleshooting are in `docs/DEPENDENCIES.md`.

## Runtime and model setup

- **Default ModelScope repository:** https://www.modelscope.cn/models/PassByYou888/whisper-large-v3-turbo-ggml
- **Upstream runtime project:** `whisper.cpp` by ggml-org, https://github.com/ggml-org/whisper.cpp (MIT).
- **Model:** Whisper large-v3-turbo, GGML f16 file `ggml-model.bin`, 1,624,555,275 bytes, SHA-256 `1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69`.
- **Download location:** `<data-root>/models/whisper-large-v3-turbo-ggml/`. Weights are never committed to Git.
- **Runtime location:** `<data-root>/runtime/whispercpp/` with `whisper-cli.exe`, `whisper.dll`, `ggml.dll`, `ggml-base.dll`, and `ggml-cpu.dll`. Runtime binaries are never committed to Git. Build them from the whisper.cpp source with CMake (`-DCMAKE_BUILD_TYPE=Release`, target `whisper-cli`) and copy the five files into that folder. The LingoFuse DLLs used by the Python service and Pascal demos are separate and live in `deploy/`.

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
python scripts\download_models.py                  # ModelScope first, HTTPS fallback
python scripts\download_models.py --check --hash   # verify local size and SHA-256 only
python scripts\download_models.py --target "<model-dir>" --check --hash
```

Expected verification output: `ok: true`, `hash_checked: true`, one file marked `ok: true`, `total_bytes` equal to 1624555275, empty `missing` and `bad` lists. The downloader skips complete files, resumes through a `.part` file, and checks exact size and SHA-256. See `docs/MODELS.md`.

## Quick start (Windows x64)

### 1. Prepare the data root, model, and runtime

```powershell
cd <repository>
$env:ASR_LAB_ROOT = (Join-Path (Get-Location) 'data')
python scripts\download_models.py --check --hash
```

If the check fails, run `python scripts\download_models.py` without `--check`. The data root holds four subfolders: `envs\whispercpp` (worker interpreter), `models\whisper-large-v3-turbo-ggml` (weights), `runtime\whispercpp` (whisper.cpp binaries), and `out` (service scratch output).

### 2. Install the worker and bridge dependencies

```powershell
python -m venv "$env:ASR_LAB_ROOT\envs\whispercpp"
& "$env:ASR_LAB_ROOT\envs\whispercpp\Scripts\python.exe" -m pip install -r requirements\model.txt
python -m pip install -r requirements\service.txt
```

### 3. Run the one-shot self-test

```powershell
python -X utf8 asr_lf_service.py --selftest --audio samples\zh.mp3 --language zh
```

Or use the helper:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_selftest.ps1 -LabRoot $env:ASR_LAB_ROOT -Audio samples\zh.mp3 -Language zh
```

A successful run prints JSON with `"ok": true` and the transcript `开放时间早上九点至下午五点`. Allow up to 300 seconds per call on slow machines because whisper-cli loads the model on every request.

### 4. Start the resident service

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1 -LabRoot $env:ASR_LAB_ROOT
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1 -Stop
```

If the LingoFuse native DLLs are not in `deploy\`, run `scripts\fetch_runtime.ps1 -Source "<lingofuse>\Binary"` first. Native DLLs and executables are not stored in Git.

### 5. Build and run the Pascal CLI demo

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_pascal_demo.ps1 `
  -Fpc "<path-to-fpc.exe>" `
  -ZCoreDir "<path-to-Z.Core.pas-folder>" `
  -LingoFusePascalDir "<path-to-lingofuse-import-folder>"
.\demos\pascal\Binary\_1700_ZASR_WhisperCPP_CLI.exe --auto
```

The build copies the four LingoFuse runtime DLLs from `deploy\` beside the executable. `--auto` starts the service, runs ten checks, and stops the service. Add `--keep-service` to leave a resident service running. Use `--transcribe --audio=<path> --language=<code>` for a single custom transcription. Run `--help` or see `docs/DEMOS.md` for all options.

### 6. Run the WebUI and mobile web demo

```powershell
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_WhisperCPP_WebUI\start_web_demo.ps1
# local: http://127.0.0.1:8092/     phone on the same LAN: http://<host-ip>:8092/
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_WhisperCPP_WebUI\start_web_demo.ps1 -Stop
```

The script starts three components: `asr_lf_service.py` on `ipc:asr`, the LingoFuse HTTP Bridge on `127.0.0.1:8082`, and the WebUI proxy on port 8092. Opening `/?demo=zh` selects and runs the built-in Chinese sample automatically. The language selector offers `auto`, `zh`, `en`, `ja`, `ko`, and `yue`; the model selector offers the single `whisper-large-v3-turbo-ggml` CPU f16 backend.

### 7. Run the audio-file batch demo

```powershell
python -X utf8 demos\file_batch\_1702_ZASR_WhisperCPP_FileReader\transcribe_files.py --input samples --out-dir out_batch --language zh --model whisper-large-v3-turbo-ggml
```

The batch demo needs the HTTP Bridge at `127.0.0.1:8082` (started by the WebUI script) or a custom `--bridge` URL. It accepts one audio file or a folder and writes a JSON report and a Markdown report.

## Quick start (Linux / macOS)

The Python service, worker, downloader, WebUI proxy, and batch client are portable. Shell helpers are included:

```bash
export ASR_LAB_ROOT="$HOME/asr-lab"
python3 scripts/download_models.py
# Create the worker environment at $ASR_LAB_ROOT/envs/whispercpp first.
# Build whisper-cli for the local platform and put it plus its shared libraries in $ASR_LAB_ROOT/runtime/whispercpp.
# Copy liblingofuse.so and its dependent libraries into deploy/ first.
bash scripts/run_selftest.sh --audio samples/zh.mp3 --language zh
bash scripts/start_service.sh
bash demos/web/_1701_ZASR_WhisperCPP_WebUI/start_web_demo.sh
bash demos/web/_1701_ZASR_WhisperCPP_WebUI/start_web_demo.sh --stop
```

Linux and macOS runtime behavior was not verified in this release. See `PLATFORM_COMPATIBILITY.md` for the exact tested scope.

## Architecture

```mermaid
flowchart LR
  P["Pascal CLI 1700"] -->|"LingoFuse ipc:asr (App ASR)"| S["asr_lf_service.py (Python control process)"]
  W["WebUI 1701 (desktop / mobile browser)"] --> H["serve_web_demo.py :8092"]
  F["File Batch 1702 (transcribe_files.py)"] -->|"POST /ASR/asr.transcribe"| B["LingoFuse HTTP Bridge :8082"]
  H -->|"POST /ASR/asr.transcribe"| B
  B --> S
  S --> C["worker whisper_cpp.py (stdlib Python; per call launches whisper-cli.exe, CPU f16, 16 threads)"]
  C --> D["models/whisper-large-v3-turbo-ggml/ggml-model.bin (1.62 GB GGML f16)"]
  C --> O["UTF-8 JSON transcript, detected/requested language, token confidence, segments, RTF"]
```

## Repository layout

- `asr_lf_service.py`: service entry point (`--info`, `--models`, `--selftest --audio`, resident service).
- `src/zasr/`: service config, protocol, worker manager, LingoFuse transport, and the single worker `workers/whisper_cpp.py`.
- `config/service.json`: service config for `whisper-large-v3-turbo-ggml`; `device` is `cpu`, `compute_type` is `f16`, `threads` is 16, and the language list has 101 accepted values.
- `scripts/download_models.py`: model downloader and checksum verifier.
- `requirements/model.txt`: worker requirements (comments only; no required packages). `requirements/service.txt`: HTTP Bridge and optional downloader helpers.
- `vendor/lingofuse/`: vendored LingoFuse Python binding and HTTP Bridge (MIT).
- `clients/pascal/`: Pascal client units (`ASR.Types.pas`, `ASR.Json.pas`, `ASR.Protocol.pas`, `ASR.Client.pas`, `ASR.Service.Manager.pas`, `ASR.ShellRunner.pas`, plus LingoFuse bindings). `ASR.ShellRunner.pas` is a local FPC-compatible copy of the LingoFuse shell runner with a UTF-8 to UTF-16 command-line fix.
- `demos/pascal/_1700_ZASR_WhisperCPP_CLI/`: Pascal CLI demo source; build output goes to `demos/pascal/Binary/` and is ignored by Git.
- `demos/web/_1701_ZASR_WhisperCPP_WebUI/`: responsive WebUI and mobile web demo (`index.html`, `serve_web_demo.py`, Windows and Unix launch scripts).
- `demos/file_batch/_1702_ZASR_WhisperCPP_FileReader/`: audio-file batch transcription demo (`transcribe_files.py`).
- `demos/screenshots/`: real-run JPG screenshots embedded at the end of this README.
- `samples/`: built-in Chinese audio sample (`zh.mp3`).
- `source-data/demo/`: sanitized real-run evidence for CPU checks, batch reports, and model verification.
- `scripts/`: model download, runtime fetch, service start, self-test, Pascal build, and Unix shell helpers.
- `docs/`: dependency, model, demo, build/run, and API documentation.
- `LICENSES/`, `THIRD_PARTY_NOTICES.md`, `LICENSE`: licenses and third-party notices.

## Service behavior and limits

- **LingoFuse API:** `asr.info`, `asr.health`, `asr.list_models`, `asr.list_languages`, `asr.transcribe`, `asr.ping`, `asr.bye`, and `asr.shutdown`. Full request and response fields are in `docs/API.md`.
- **Accepted audio:** whisper.cpp decodes WAV, MP3, FLAC, and OGG with its built-in miniaudio backend. The control service accepts common extensions (`.wav`, `.mp3`, `.flac`, `.m4a`, `.ogg`, `.opus`, `.aac`, `.wma`, `.webm`), but containers not supported by miniaudio may fail at inference time. WAV/MP3/FLAC are the safest inputs.
- **Audio size:** the service accepts files up to 256 MB; the WebUI upload proxy accepts up to 128 MB.
- **Long audio:** whisper.cpp processes the whole clip with chunking and beam search. On CPU the bundled 5.6-second clip takes about 10 seconds, so RTF is above 1 on this CPU-only validation machine. For interactive demos, keep clips short (tens of seconds).
- **Language:** `auto` lets Whisper detect the language. Passing a concrete code (`zh`, `en`, `ja`, `ko`, `yue`, and 95 more) forces that language. Unknown codes return `LANGUAGE_UNSUPPORTED`. If a concrete language is forced, whisper-cli's JSON reports `language_probability: null`, which the service normalizes to `0.0`.
- **Text style and ITN:** Whisper emits punctuated, cased text. `raw_text` is the concatenated Whisper segment text; `text` normalizes whitespace and removes accidental spaces only between adjacent CJK characters. There is no separate ITN stage; `use_itn` is accepted for compatibility, `itn` is `false`, and `requested_itn` echoes the caller value.
- **Context prompt:** `context` (or `prompt`) and `hotwords` are trimmed and bounded by the worker; the non-empty value is passed to `whisper-cli --prompt`.
- **Confidence and timing:** `confidence` is the average `p` value of non-special Whisper tokens rounded to four decimals (0.9307 for the bundled clip). `segments` carry start/end in seconds (from whisper.cpp millisecond offsets), normalized `text`, and `raw_text`. Per-word timings are not exposed. `language_probability` is the reported probability when available, otherwise `0.0`.
- **Emotion and event fields:** Whisper does not report speech emotion or audio-event tags. `emotion` and `event` are empty strings, `tags` is `[]`.
- **Network:** transcription is fully offline after weights and runtime are installed. The downloader and WebUI server use localhost only unless the user opens the WebUI to the LAN for a phone demo.

## Documentation

- `docs/DEPENDENCIES.md`: Python versions, whisper.cpp runtime, CPU setup, and troubleshooting.
- `docs/MODELS.md`: model repository, file size, checksum, download, verification, and license.
- `docs/DEMOS.md`: startup and verification for demos 1700, 1701, and 1702.
- `docs/BUILD_AND_RUN.md`: building whisper.cpp, starting the service, and compiling the Pascal demo.
- `docs/API.md`: LingoFuse API, error codes, and HTTP Bridge/WebUI routes.
- `PLATFORM_COMPATIBILITY.md`: verified platform and compiler scope.
- `demos/pascal/LEDGER.md`: demo numbering and ownership ledger.

## License

- Original code and documentation in this repository: Apache-2.0, see `LICENSE`.
- Third-party dependencies and model terms: see `THIRD_PARTY_NOTICES.md` and `LICENSES/`.
- Model weights: Whisper large-v3-turbo is MIT (OpenAI); the GGML conversion is distributed under the same MIT terms. `whisper.cpp`: MIT; LingoFuse: MIT; Flask: BSD-3-Clause. See `LICENSES/whisper.cpp-MIT.txt` and `LICENSES/whisper-large-v3-turbo-MIT.txt`.

## Demo screenshots

### 1700 · Pascal CLI (`10/10 PASS`, CPU f16)

![Pascal CLI 10/10 PASS](demos/screenshots/1700_pascal_cli.jpg)

### 1701 · WebUI desktop (LingoFuse HTTP Bridge -> ipc:asr, CPU f16)

![WebUI desktop](demos/screenshots/1701_webui_desktop.jpg)

### 1701 · WebUI narrow / mobile layout

![WebUI mobile](demos/screenshots/1701_webui_mobile.jpg)

### 1702 · Audio-file batch transcription demo (1/1 Chinese file, CPU f16)

![File batch demo](demos/screenshots/1702_file_batch.jpg)

## Licensing and legal risk self-assessment checklist

> This checklist is an engineering self-assessment. It is not legal advice and does not warrant clean title; read the root `LICENSE`, `THIRD_PARTY_NOTICES.md` and `LICENSES/` before use or distribution.

- **Root license**: Apache-2.0 (see the root `LICENSE`); third-party components retain their own licenses.
- **Source redistribution**: keep the root `LICENSE`, copyright notices, source-file headers and third-party license notices; when modifying third-party files, keep the original notices and state the changes.
- **Binary and model distribution**: ship this repository's license and third-party notices with the package; if Release assets contain third-party libraries or models, attach their full license texts and attribution as required upstream.
- **Commercial / closed-source distribution**: check the attribution, source-code availability, patent and redistribution obligations of the root license and every third-party license.
- **Patents and standards**: where codecs, algorithms, models or industry standards are involved, the repository license grants no patent license; perform your own FTO / patent assessment before commercial distribution.
- **No warranty**: the software is provided "as is", without warranties of merchantability, fitness for a particular purpose or non-infringement; use at your own risk.
- **Conclusion**: if you cannot accept any residual risk above, replace the relevant components, obtain a license, or stop using or distributing the project.

<!-- ZMODELS:START -->
## Available Models (ModelScope PassByYou888)

The local models used by this project are hosted by [PassByYou888](https://www.modelscope.cn/organization/PassByYou888) on ModelScope (15 applicable models). See [MODELS.md](MODELS.md) for each model's role in this project, upstream origin, license and download command. Web archive: [zpascal.net/models.html](https://zpascal.net/models.html).

Applicable models: `campplus-3dspeaker-16k`, `frcrn-ans-cirm-16k`, `emotion2vec-plus-large`, `zipformer-audio-tagging`, `dolphin-cn-dialect-base`, `dolphin-small`, `tele-speech-asr1.0-base`, `seaco-paraformer-large`, `belle-whisper-large-v3-turbo-zh-ct2`, `glm-asr-nano-2512`, `dolphin-cn-dialect-small`, `chinese-wav2vec2-base`, `speech-eres2netv2-sv-zh-cn-16k`, `speech-campplus-speaker-diarization-common`, `tele-speech-asr1.0-large-kespeech`
<!-- ZMODELS:END -->
