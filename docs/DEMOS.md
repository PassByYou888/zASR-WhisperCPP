# Demos

zASR-WhisperCPP ships three demos around one resident service process:

- `1700` Pascal CLI self-test and single-file transcription (`demos/pascal/_1700_ZASR_WhisperCPP_CLI/`).
- `1701` Responsive WebUI and mobile web demo (`demos/web/_1701_ZASR_WhisperCPP_WebUI/`).
- `1702` Audio-file batch transcription (`demos/file_batch/_1702_ZASR_WhisperCPP_FileReader/`).

All three use the same service on App `ASR` / endpoint `ipc:asr`, the same single model `whisper-large-v3-turbo-ggml`, and the same bundled Chinese sample `samples/zh.mp3`.

## Shared prerequisites

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
# Worker venv at $env:ASR_LAB_ROOT\envs\whispercpp
# Model at $env:ASR_LAB_ROOT\models\whisper-large-v3-turbo-ggml\ggml-model.bin
# Runtime at $env:ASR_LAB_ROOT\runtime\whispercpp\whisper-cli.exe
python scripts\download_models.py --check --hash
powershell -ExecutionPolicy Bypass -File scripts\fetch_runtime.ps1 -Source "<lingofuse>\Binary"
```

## 1700: Pascal CLI demo

- Source: `demos/pascal/_1700_ZASR_WhisperCPP_CLI/zasr_demo_cli.lpr`.
- Build: `powershell -ExecutionPolicy Bypass -File scripts\build_pascal_demo.ps1` with `Fpc`, `ZCoreDir`, and `LingoFusePascalDir`.
- Output: `demos\pascal\Binary\_1700_ZASR_WhisperCPP_CLI.exe` (ignored by Git).
- Run: `_1700_ZASR_WhisperCPP_CLI.exe --auto` starts the service, runs ten checks, writes result JSON and run log, and stops the service. `--keep-service` leaves the service resident. `--transcribe --audio=<path> --language=<code>` performs one custom transcription.
- Ten checks: `service_ready`, `client_connect`, `info`, `list_models`, `list_languages`, `transcribe_whispercpp`, `error_unknown_model`, `error_missing_audio`, `model_ready`, `service_stopped`.
- Verified result: 10/10 PASS on Windows x64 CPU; `samples/zh.mp3` (5.62 seconds) returned `开放时间早上九点至下午五点` in 9.75 seconds, RTF 1.734, `lang=zh`, `device=cpu`, `compute_type=f16`. The language list reports 101 accepted values with default `auto`. Evidence is in `source-data/demo/_1700_ZASR_WhisperCPP_CLI_result_cpu.json` and `_1700_ZASR_WhisperCPP_CLI_run_cpu.log`.

## 1701: WebUI and mobile web demo

- Source: `demos/web/_1701_ZASR_WhisperCPP_WebUI/` (`index.html`, `serve_web_demo.py`, Windows and Unix start scripts).
- Start: `powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_WhisperCPP_WebUI\start_web_demo.ps1 -LabRoot $env:ASR_LAB_ROOT`.
- Stop: add `-Stop`.
- Ports: WebUI proxy `0.0.0.0:8092`, LingoFuse HTTP Bridge `127.0.0.1:8082`, LingoFuse IPC `ipc:asr`. Both ports can be changed by script parameters; `serve_web_demo.py --host 127.0.0.1` restricts the UI to the local machine.
- Browser behavior: choose the built-in Chinese sample or upload/drop an audio clip (up to 128 MB), choose language from `auto`, `zh`, `en`, `ja`, `ko`, or `yue`, select the single model `whisper-large-v3-turbo-ggml` (CPU f16), and press Transcribe audio. The page shows the transcript, language tag `Zh`, device `CPU`, compute type `F16`, segment count, token confidence, audio length, processing time, RTF, and Copy/Download TXT buttons. `GET /?demo=zh` auto-runs the Chinese sample.
- API routes: `GET /api/health`, `POST /api/sample` with `{"name": "zh.mp3"}`, and `POST /api/transcribe` with raw audio bytes in the body. The proxy sends `audio_path` to the HTTP Bridge which calls `POST /ASR/asr.transcribe`.
- Verified result: desktop and mobile viewport captures both produced `开放时间早上九点至下午五点` in 10.5 seconds processing (RTF 1.876, mean token confidence 93.1%).
- Screenshots: `demos/screenshots/1701_webui_desktop.jpg` (1440x900) and `demos/screenshots/1701_webui_mobile.jpg` (500x1525).

## 1702: Audio-file batch demo

- Source: `demos/file_batch/_1702_ZASR_WhisperCPP_FileReader/transcribe_files.py`.
- Run: `python -X utf8 demos\file_batch\_1702_ZASR_WhisperCPP_FileReader\transcribe_files.py --input samples --out-dir out_batch --language zh --model whisper-large-v3-turbo-ggml`.
- Inputs: a single audio file or a directory (`--recursive` to descend). Output: per-file numbered TXT/JSON, `batch_report.json`, and `batch_report.md`.
- Needs the HTTP Bridge at `127.0.0.1:8082` (or `--bridge http://<host>:<port>`); service and bridge must run on the same machine because the bridge receives local `audio_path`.
- Verified result: 1/1 succeeded for `samples/zh.mp3`: 5.62 seconds audio, 10.52 seconds inference, RTF 1.871, wall 11.30 seconds, `[zh/cpu/f16]`. The report notes that the ITN flag is compatibility-only because whisper.cpp has no separate ITN stage. Evidence is in `source-data/demo/batch_cpu_20261223.json`, `.md`, and `.log`.

## Screenshot and evidence map

- `demos/screenshots/1700_pascal_cli.jpg`: Pascal CLI 10/10 PASS screen rendering derived from the real result JSON.
- `demos/screenshots/1701_webui_desktop.jpg`: real desktop browser screenshot of the Chinese sample result.
- `demos/screenshots/1701_webui_mobile.jpg`: real mobile-viewport browser screenshot of the Chinese sample result.
- `demos/screenshots/1702_file_batch.jpg`: file-batch run rendering derived from the real batch report.
- `source-data/demo/screenshots_manifest.json`: dimensions, byte sizes, and SHA-256 of all four JPGs.

## Troubleshooting

- **Service does not start from CLI:** set `ASR_LF_ROOT` to the repository root, `ASR_LAB_ROOT` to the data root, and optionally `ASR_SERVICE_PYTHON` to a control Python that can `import lingofuse`. If omitted, the Pascal client searches available Python interpreters for one that imports `lingofuse`.
- **Service says runtime missing:** confirm `whisper-cli.exe`, `whisper.dll`, `ggml.dll`, `ggml-base.dll`, and `ggml-cpu.dll` are all in `<ASR_LAB_ROOT>/runtime/whispercpp/`.
- **WebUI says bridge unavailable:** check port 8082 with the bridge process and confirm `deploy\LingoFuse64.dll` exists. Restart via the start script `-Stop` then start again.
- **Port 8092 already in use:** pass `-WebPort 8093` (and optional `-BridgePort`) to the start script; open the matching URL.
- **Batch returns HTTP 200 but `ok: false`:** inspect the JSON error code in the report; the bridge transport can succeed while the service reports `AUDIO_NOT_FOUND` or `LANGUAGE_UNSUPPORTED`.
- **First result is slow:** expected. Each call starts a fresh `whisper-cli` process and loads the 1.6 GB f16 model; the bundled 5.6-second clip takes about 10 seconds on the validation CPU.