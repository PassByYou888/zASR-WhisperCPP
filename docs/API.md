# API Reference

zASR-WhisperCPP exposes a LingoFuse service on App `ASR` and endpoint `ipc:asr`. The Pascal CLI talks to the service directly through LingoFuse. The WebUI and the file-batch demo talk to the same service through the LingoFuse HTTP Bridge.

## Wire format

Requests and responses are UTF-8 JSON. The protocol version is 1.

Request envelope:

```json
{"v": 1, "seq": 7, "data": {"model": "whisper-large-v3-turbo-ggml", "audio_path": "samples/zh.mp3", "language": "zh", "use_itn": true}}
```

Success envelope:

```json
{"ok": true, "v": 1, "api": "asr.transcribe", "data": {}, "meta": {"elapsed_ms": 11461.1, "uid": "", "ts": 1797976743, "api": "asr.transcribe"}}
```

Error envelope:

```json
{"ok": false, "v": 1, "api": "asr.transcribe", "error": {"code": "AUDIO_NOT_FOUND", "message": "audio file does not exist: missing.wav"}, "meta": {}}
```

The `meta` fields are elapsed milliseconds for this call, caller uid when available, a Unix timestamp, and the API name. `data` is omitted or empty on errors. The service also accepts a bare JSON object as `data` when no envelope is used.

## API methods

### `asr.info`

Returns a service information object describing the service.

Important fields:

- `name`: `zASR-WhisperCPP`
- `version`: `1.0.0`
- `app`: `ASR`
- `endpoint`: `ipc:asr`
- `default_model`: `whisper-large-v3-turbo-ggml`
- `models_total`, `models_ready`, `transcribe_count`, `fail_count`
- `models`: per-model status list

Example:

```json
{"ok": true, "v": 1, "api": "asr.info", "data": {"name": "zASR-WhisperCPP", "version": "1.0.0", "app": "ASR", "endpoint": "ipc:asr", "default_model": "whisper-large-v3-turbo-ggml", "models_total": 1, "models_ready": 0, "transcribe_count": 0, "fail_count": 0, "models": []}}
```

### `asr.health`

Returns a compact status object with `ok`, `name`, `app`, `endpoint`, `default_model`, `models_total`, `models_ready`, `transcribe_count`, and `fail_count`.

### `asr.list_models`

Returns `{"models": [status...], "default": "whisper-large-v3-turbo-ggml"}`. Each model status includes `id`, `title`, `status` (`stopped`, `starting`, `ready`, `error`), `enabled`, `model_dir`, `missing_files`, `python_ok`, and `model_ok`. The service lists one model, `whisper-large-v3-turbo-ggml`.

### `asr.list_languages`

Optional parameter: `model` (defaults to `whisper-large-v3-turbo-ggml`; aliases are accepted).

Returns `{"model": "whisper-large-v3-turbo-ggml", "languages": ["auto", "af", ... "zh", "yue"], "default": "auto"}`. There are 101 accepted values: `auto` plus 100 concrete language codes. `zh`, `en`, `ja`, `ko`, and `yue` are the ones exposed in the WebUI dropdown.

### `asr.transcribe`

Parameters:

- `audio_path` (required): absolute or relative path to a local audio file. Relative paths resolve against the service working directory. `input` is accepted as an alias.
- `language` (optional, default `auto`): `auto` for Whisper language detection, or one of the 100 concrete codes. Codes are lowercased; `cn`, `chinese`, `mandarin`, and `zh-cn` normalize to `zh`. Other values return `LANGUAGE_UNSUPPORTED`.
- `use_itn` (optional, default `true`): accepted for compatibility with other zASR backends. whisper.cpp has no separate inverse text normalization stage, so `itn` is always `false` in the response and `requested_itn` echoes the caller value.
- `context` (optional, default empty): up to 2000 characters of in-context text. `prompt` is accepted as an alias.
- `hotwords` (optional, default empty): up to 500 characters of hotwords. A JSON array of strings is also accepted; items are joined with the Chinese enumeration comma. When `context` is empty, `hotwords` is used as the prompt.
- The worker appends `--prompt <text>` to `whisper-cli.exe` when the normalized `context` or `hotwords` value is non-empty.
- `model` (optional, default `whisper-large-v3-turbo-ggml`): model id or alias (`whispercpp`, `whisper-cpp`, `whisper.cpp`, `whisper-large-v3-turbo`, `large-v3-turbo`, `ggml-large-v3-turbo`, `whispercpp-large-v3-turbo`). `engine` is accepted as an alias for `model`.

Response `data` fields:

- `text`, `raw_text`: Whisper produces punctuated text. `raw_text` is the concatenated segment text from whisper-cli JSON, trimmed. `text` collapses repeated whitespace and removes spaces only between adjacent CJK characters; spaces next to Latin words or digits remain.
- `language`: the language reported by whisper-cli, or the concrete requested language when whisper-cli does not report one. With `language=zh` the bundled sample reports `zh`.
- `requested_language`: the normalized caller value (`auto`, `zh`, and so on).
- `language_probability`: language detection probability from whisper-cli when available; `0.0` when the language is forced and whisper-cli reports null.
- `confidence`: mean of the `p` values of non-special Whisper tokens across all segments, rounded to four decimals; `0.0` when no tokens are returned. For `samples/zh.mp3` with `language=zh` the value is `0.9307`.
- `emotion`, `event`: always empty strings because Whisper does not emit emotion or audio-event tags.
- `itn`: always `false`. `requested_itn`: echoes the caller `use_itn` value.
- `requested_context`: boolean, `true` when a non-empty `context` or `hotwords` reached the service.
- `requested_context_chars`: length of the normalized `context` string after trimming and truncation.
- `requested_hotwords`: boolean, `true` when non-empty `hotwords` reached the service.
- `tags`: always an empty list for this backend.
- `segments`: array of spans with `start`, `end`, `text`, and `raw_text`. `start` and `end` are seconds derived from whisper-cli millisecond offsets. Per-word timings and per-word confidence are not exposed in this release.
- `duration_s`: audio duration in seconds.
- `sample_rate`: source sample rate in Hz (48000 for the bundled MP3).
- `channels`: source channel count.
- `elapsed_s`: wall time of the whisper-cli process, including model load, audio decode, and inference.
- `rtf`: real-time factor, `elapsed_s / duration_s`; greater than 1 on the validation CPU because every call reloads the model.
- `device`: `cpu` in this release.
- `compute_type`: `f16` for the bundled GGML f16 model, taken from whisper-cli JSON `model.ftype`.
- `audio_path`, `audio_bytes`, `audio_format`.
- `model`, `model_id`: `whisper-large-v3-turbo-ggml`.
- `wall_ms`: end-to-end time measured by the service, including process launch and worker scheduling.

Example response data from a fresh selftest on `samples/zh.mp3` (CPU f16, `language=zh`):

```json
{
  "text": "开放时间早上九点至下午五点",
  "raw_text": "开放时间早上九点至下午五点",
  "language": "zh",
  "requested_language": "zh",
  "language_probability": 0.0,
  "confidence": 0.9307,
  "emotion": "",
  "event": "",
  "itn": false,
  "requested_itn": true,
  "tags": [],
  "segments": [
    {
      "start": 0.0,
      "end": 5.61,
      "text": "开放时间早上九点至下午五点",
      "raw_text": "开放时间早上九点至下午五点"
    }
  ],
  "duration_s": 5.622,
  "sample_rate": 48000,
  "channels": 1,
  "elapsed_s": 10.141,
  "rtf": 1.8039,
  "device": "cpu",
  "compute_type": "f16",
  "audio_bytes": 44973,
  "audio_format": "mp3",
  "model": "whisper-large-v3-turbo-ggml",
  "model_id": "whisper-large-v3-turbo-ggml",
  "wall_ms": 11461.1
}
```

Notes:

- `audio_path` is an absolute local path in the raw JSON response. The WebUI adds `audio_name` and uses the basename in its display; sanitized evidence replaces the path with `<repo>/samples/zh.mp3` or `samples/zh.mp3`.
- The service checks extension, existence, non-empty size, and the 256 MB limit before starting a worker.
- Allowed extensions: `.wav`, `.mp3`, `.flac`, `.m4a`, `.ogg`, `.opus`, `.aac`, `.wma`, `.webm`. whisper.cpp's miniaudio backend decodes WAV, MP3, FLAC, and OGG in this release; other containers may fail at inference time.
- Each transcription launches `whisper-cli.exe` with `-t 16`, `-bs 5`, `-bo 5`, `-ojf`, `-np`, and `-nt`, then removes its temporary JSON directory after parsing.

### `asr.ping`

Returns `{"pong": true, "uptime_s": <seconds>}`. Used by health checks.

### `asr.bye`

Releases the caller. The service tracks connected callers and can stay resident after a client disconnects.

### `asr.shutdown`

Stops the service and its worker process. Optional `reason` is recorded in the service log.

## Error codes

- `BAD_REQUEST`: invalid request JSON or parameter type.
- `UNKNOWN_API`: API name is not registered.
- `UNKNOWN_MODEL`: model id or alias is unknown. The message lists known ids.
- `MODEL_DISABLED`: model is disabled in `config/service.json`.
- `MODEL_NOT_READY`: worker has not finished loading its configuration.
- `MODEL_MISSING`: model directory, model file, or `whisper-cli` runtime is missing.
- `MODEL_INCOMPLETE`: the required model file is absent or too small.
- `MODEL_LOAD_FAILED`: whisper-cli or the model could not be initialized.
- `AUDIO_REQUIRED`: `audio_path` was not provided.
- `AUDIO_NOT_FOUND`: file does not exist.
- `AUDIO_EMPTY`: file size is zero.
- `AUDIO_TOO_LARGE`: file exceeds the 256 MB service limit.
- `AUDIO_UNSUPPORTED`: extension is not in the allowed list.
- `LANGUAGE_UNSUPPORTED`: language code is not in the model's 101-value list.
- `INFERENCE_FAILED`: whisper-cli execution, audio decoding, or JSON parsing failed.
- `INTERNAL`: unexpected service error.

Every error response uses `{"ok": false, "error": {"code": "...", "message": "..."}}` and keeps the same `v`, `api`, and `meta` fields as success responses.

## LingoFuse HTTP Bridge

`vendor/lingofuse/bridge.py` listens on `http://127.0.0.1:8082` by default. It maps HTTP POST requests to LingoFuse methods by path:

```text
POST http://127.0.0.1:8082/ASR/asr.transcribe
Content-Type: application/json

{"audio_path": "...", "language": "zh", "use_itn": true, "model": "whisper-large-v3-turbo-ggml", "context": "optional domain terms or reference text", "hotwords": "optional hotwords"}
```

The bridge accepts a JSON `data` object in the POST body, forwards it to App `ASR` on `ipc:asr`, and returns the service JSON envelope. A successful call returns HTTP 200 with `"ok": true`; model, audio, or inference errors are returned in a JSON error envelope. The WebUI and file-batch demo both use this route.

## WebUI routes

`serve_web_demo.py` listens on port 8092 and provides:

- `GET /` or `GET /index.html`: serves the responsive single-page WebUI. Query parameter `?demo=zh` or `?demo=cn` selects and runs the built-in Chinese sample automatically.
- `GET /api/health`: calls the bridge `asr.ping` and returns `ok`, bridge URL, HTTP status, bridge response, and upload output directory.
- `POST /api/sample`: JSON body `{"name": "zh.mp3", "language": "zh", "use_itn": true, "model": "whisper-large-v3-turbo-ggml"}`. Transcribes the bundled Chinese sample and returns `{"ok": true, "data": {...}}` with `audio_name` added. Only `zh.mp3` is a valid sample in this release.
- `POST /api/transcribe`: raw audio bytes in the request body, optional query parameters `language`, `use_itn`, `model`, and header `X-Filename`. Limited to 128 MB. Saves to `<out_dir>/uploads` with a sanitized timestamped name and forwards the absolute path to the service.

The WebUI server binds to `0.0.0.0` by default so a phone on the same network can connect; pass `--host 127.0.0.1` to restrict access to the local machine. It uses only the Python standard library. Uploaded audio stays on the local machine.

## Pascal client

`clients/pascal/` exposes the typed client used by the CLI demo:

- `ASR.Types.pas`: records for service info, model list, language list, and transcripts.
- `ASR.Protocol.pas`: JSON envelope and error parsing.
- `ASR.Client.pas`: LingoFuse client calls for all eight APIs.
- `ASR.Service.Manager.pas`: starts and stops the Python service, finds the service script and control Python, and waits for readiness.
- `ASR.ShellRunner.pas`: local FPC-compatible copy of the LingoFuse shell runner with a UTF-8 to UTF-16 command-line fix. Delphi uses the original `BuildWideChar`; FPC uses `UTF8Decode`.
- `ASR.Json.pas`: small JSON helpers.
- LingoFuse binding units: `lingofuse_import.pas` and `lingofuse_helper.pas`.

The CLI calls `ASRClient.Info`, `ListModels`, `ListLanguages`, `Transcribe`, and the manager's `StartService` and `StopService`. See `docs/BUILD_AND_RUN.md` for compiler flags.