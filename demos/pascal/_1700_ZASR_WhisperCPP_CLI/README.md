# 1700 — zASR-WhisperCPP Pascal CLI Demo

`zasr_demo_cli.lpr` is the reference Object Pascal client and command-line demo for the zASR-WhisperCPP service (App `ASR`, endpoint `ipc:asr`). It compiles with FPC 3.2.2 in Delphi mode and uses the shared Pascal units in `clients/pascal/`.

## What it demonstrates

- Launching or attaching to the Python ASR service through `ASR.Service.Manager.pas`.
- Connecting a Pascal LingoFuse client to `ipc:asr`.
- Calling `asr.info`, `asr.list_models`, `asr.list_languages`, and `asr.transcribe`.
- Handling service errors (`UNKNOWN_MODEL`, `AUDIO_NOT_FOUND`).
- Writing a JSON result file and a plain-text run log beside the executable.
- Clean shutdown of a privately launched service.

## Build

From the repository root:

```powershell
$env:FPC = "<path-to-fpc.exe>"
$env:Z_CORE_DIR = "<dir-containing-Z.Core.pas>"
$env:LINGOFUSE_PASCAL_DIR = "<dir-containing-lingofuse_import.pas>"
powershell -ExecutionPolicy Bypass -File scripts\build_pascal_demo.ps1
```

Or pass paths explicitly:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_pascal_demo.ps1 `
  -Fpc "<path-to-fpc.exe>" -ZCoreDir "<dir-containing-Z.Core.pas>" -LingoFusePascalDir "<dir-containing-lingofuse_import.pas>"
```

The script compiles `zasr_demo_cli.lpr` with `fpc -Mdelphi`, adds `clients\pascal` to the unit path (including `ASR.ShellRunner.pas`), and copies the four LingoFuse DLLs from `deploy/` to `demos\pascal\Binary\`.

`ASR.ShellRunner.pas` is required for the FPC Windows build: it fixes UTF-8 to UTF-16 command-line conversion in `CreateProcessW` (`ASRBuildWideChar` uses `UTF8Decode` on FPC and keeps `BuildWideChar` on Delphi).

## Run

```powershell
$env:ASR_LF_ROOT = (Get-Location).Path
$env:ASR_LAB_ROOT = "<data-root>"
$env:ASR_SERVICE_PYTHON = "<control-python>\python.exe"
.\demos\pascal\Binary\_1700_ZASR_WhisperCPP_CLI.exe --auto
```

Options:

- `--auto`: run the full 10-check self-test and exit. This is the default when no mode flag is given.
- `--transcribe`: transcribe one file using an existing or newly started service.
- `--audio=<path>`: input audio file; the default is `samples/zh.mp3` in self-test mode.
- `--language=<code>`: default `zh`. Accepts `auto` or any of the 100 language codes listed by the model, including `en`, `ja`, `ko`, and `yue`. Unknown codes are rejected by the service.
- `--model=<id>`: default `whisper-large-v3-turbo-ggml`; aliases such as `whispercpp`, `whisper.cpp`, `whisper-large-v3-turbo`, and `large-v3-turbo` are accepted.
- `--no-itn`: send `use_itn=false` for API compatibility; whisper.cpp has no separate ITN stage and the response reports `itn: false` in either mode.
- `--endpoint=<endpoint>`: default `ipc:asr`.
- `--keep-service`: do not stop the service after the run.

Single-file example:

```powershell
.\demos\pascal\Binary\_1700_ZASR_WhisperCPP_CLI.exe --transcribe --audio=samples\zh.mp3 --language=zh --keep-service
```

This backend runs on CPU only: the response reports `device=cpu` and `compute_type=f16`. If `ASR_SERVICE_PYTHON` is unset, the service manager searches the working Python installations and the project virtual environment, tests `import lingofuse`, and picks the first working control Python. The worker environment is expected at `<ASR_LAB_ROOT>\envs\whispercpp`, the model at `<ASR_LAB_ROOT>\models\whisper-large-v3-turbo-ggml\ggml-model.bin`, and the runtime at `<ASR_LAB_ROOT>\runtime\whispercpp\whisper-cli.exe`.

## Outputs

- `demos\pascal\Binary\_1700_ZASR_WhisperCPP_CLI_result.json`: structured run summary with `passed`, `total`, `ok`, each check, and transcription metadata.
- `demos\pascal\Binary\_1700_ZASR_WhisperCPP_CLI_run.log`: human-readable PASS/FAIL log.
- Console output ends with `RESULT: 10/10 PASS` on success; exit code is 0.

## The 10 checks

- `service_ready`
- `client_connect`
- `info`
- `list_models`
- `list_languages` (expects at least 50 entries; the model reports 101 including `auto`)
- `transcribe_whispercpp`
- `error_unknown_model`
- `error_missing_audio`
- `model_ready`
- `service_stopped`

## Verified evidence

- CPU: `10/10 PASS`, exit code 0, on Windows x64 with FPC 3.2.2; the 5.622-second Chinese sample transcribed as `开放时间早上九点至下午五点` in 9.747 seconds (reported as 9.75 s, RTF 1.734, device `cpu`, compute type `f16`, language `zh`). See `source-data/demo/_1700_ZASR_WhisperCPP_CLI_result_cpu.json` and `_1700_ZASR_WhisperCPP_CLI_run_cpu.log`.
- GPU: not supported by this backend.
- Screenshot: `demos/screenshots/1700_pascal_cli.jpg`.

## Troubleshooting

- If the demo cannot find `asr_lf_service.py`, run the executable from the repository layout under `demos\pascal\Binary\`; the service manager searches upward from the executable directory, or set `ASR_LF_ROOT` to the repository root.
- If the service fails to start, inspect `demos\pascal\Binary\asr_service_stdout.log` and `logs\asr_service.log`.
- If the worker reports missing files or a missing runtime, run `python scripts\download_models.py --check --hash`, verify `envs\whispercpp\Scripts\python.exe` exists under your `ASR_LAB_ROOT`, and confirm `runtime\whispercpp\whisper-cli.exe` plus its DLLs exist.
- If FPC reports `CreateProcess failed: 2`, verify the build included `clients\pascal` and compiled `ASR.ShellRunner.pas` instead of an older `Z.ShellRunner.pas`.
- The demo writes raw local paths into its result JSON and log. Sanitize any copied evidence before committing it to a public repository.