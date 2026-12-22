# 1702 — zASR-WhisperCPP File Batch Transcription Demo

`transcribe_files.py` transcribes a single audio file or a whole folder through the LingoFuse HTTP Bridge and writes structured JSON and readable Markdown reports alongside a console summary.

## Prerequisites

- The zASR-WhisperCPP service must be running on `ipc:asr` (App `ASR`) and the LingoFuse HTTP Bridge on `http://127.0.0.1:8082` (or another `--bridge` URL).
- Python 3 standard library only.
- The worker environment, model, and whisper.cpp runtime must already be installed under `ASR_LAB_ROOT`; see `docs/BUILD_AND_RUN.md`.

Start the service and Bridge with the WebUI launcher:

```powershell
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_WhisperCPP_WebUI\start_web_demo.ps1 `
  -LabRoot $env:ASR_LAB_ROOT -Python "python.exe" -BridgePort 8082 -WebPort 8092
```

Or start them manually:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1 -LabRoot $env:ASR_LAB_ROOT
python -X utf8 vendor\lingofuse\bridge.py --endpoint ipc:asr --app ASR --port 8082 --timeout 300000 --no-precheck
```

## Run

Single file:

```powershell
python -X utf8 demos\file_batch\_1702_ZASR_WhisperCPP_FileReader\transcribe_files.py `
  --input samples\zh.mp3 --language zh --model whisper-large-v3-turbo-ggml --out-dir out_batch_one
```

Folder:

```powershell
python -X utf8 demos\file_batch\_1702_ZASR_WhisperCPP_FileReader\transcribe_files.py `
  --input samples --recursive --language zh --model whisper-large-v3-turbo-ggml --out-dir out_batch
```

## Options

- `--input`: required. Audio file or folder.
- `--recursive`: walk sub-folders when input is a folder.
- `--extensions`: comma-separated extensions without dots, for example `mp3,wav,flac`. Default uses the standard audio extension list.
- `--language`: default `zh`. Accepts `auto` or any of the 100 language codes listed by the model, including `en`, `ja`, `ko`, and `yue`. Validated by the service.
- `--no-itn`: send `use_itn=false` for API compatibility; whisper.cpp has no separate ITN stage, so the response `itn` field is always `false`. The report notes that the ITN flag is compatibility-only.
- `--model`: model id or alias (default `whisper-large-v3-turbo-ggml`).
- `--bridge`: bridge base URL (default `http://127.0.0.1:8082`).
- `--out-dir`: report directory. Default is `<repo>/out/batch_<timestamp>`.
- `--timeout`: per-file HTTP timeout in seconds.

## Outputs

- `batch_report.json`: `demo`, `generated_at`, `input`, `model`, `language`, `use_itn`, `bridge`, `total`, `ok_count`, `fail_count`, `total_audio_s`, `total_elapsed_s`, `wall_s`, and an `items` array. Each successful item contains `index`, `file`, `path`, `ok`, `text`, `raw_text`, `language`, `language_probability`, `compute_type`, `device`, `model`, `duration_s`, `elapsed_s`, `rtf`, `wall_ms`, and `audio_bytes`; failed items contain `error_code` and `error_message`.
- `batch_report.md`: Markdown report with one heading and block per file plus the summary lines, including a note that ITN is compatibility-only for whisper.cpp.
- Console: one `OK` or `FAIL` line per file, then `Summary: X/Y succeeded | audio ... | inference ... | wall ...`.

The batch script prints the absolute path in progress lines and report `path` fields. Sanitize paths before sharing reports outside the local machine; the committed evidence under `source-data/demo/` has been sanitized.

## Verified result

Recorded on CPU with compute type `f16` through the LingoFuse HTTP Bridge on port 8082:

- Input: `samples\zh.mp3` (the only bundled sample).
- Result: `Summary: 1/1 succeeded | audio 5.62s | inference 10.52s | wall 11.30s`.
- Chinese `zh.mp3`: 5.622 seconds of audio, 10.521 seconds inference, RTF 1.8714, model `whisper-large-v3-turbo-ggml`, device `cpu`, compute type `f16`, transcript `开放时间早上九点至下午五点`, raw text `开放时间早上九点至下午五点`.
- Evidence: `source-data/demo/batch_cpu_20261223.json`, `batch_cpu_20261223.md`, `batch_cpu_20261223.log`; screenshot `demos/screenshots/1702_file_batch.jpg` (1380x357).

## Notes and troubleshooting

- Files are processed sequentially. The batch script does not parallelize requests.
- Every file is a separate `asr.transcribe` call, and each call reloads the `whisper-cli` model. Expect roughly 10 seconds of inference for each 5.6-second clip on the validation CPU.
- Whisper generates its own punctuation; there is no separate ITN stage. `use_itn` is accepted for compatibility but ignored by the backend.
- If `--extensions` is omitted, the allowed list is `.wav`, `.mp3`, `.flac`, `.m4a`, `.ogg`, `.opus`, `.aac`, `.wma`, `.webm`. whisper.cpp miniaudio decoding is verified for WAV, MP3, FLAC, and OGG.
- If bridge connection is refused, ensure `bridge.py` is listening on the chosen port and the service is healthy. See `docs/DEMOS.md` for full startup.
- On Windows PowerShell, prefix with `-X utf8` to print Chinese transcripts correctly in the console.
- Exit code is 0 when all files succeed, 1 on partial failure, and 2 on input/usage errors.