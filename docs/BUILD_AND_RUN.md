# Build and Run

> **Z core units are bundled**: the complete Z core Pascal source copy ships in `demos\pascal\zcore`; `-ZCoreDir` / `Z_CORE_DIR` defaults to that folder, so no external Z core path is required.


This guide builds the zASR-WhisperCPP runtime, service, worker environment, Pascal CLI demo, WebUI demo, and file-batch demo from a clean checkout. The verified platform is Windows x64 with FPC 3.2.2, Python control 3.14.7, Python 3.12.10 worker venv, whisper.cpp 1.9.6-dev, and CMake with Visual Studio 2022. Linux/macOS helper scripts are provided but not runtime-validated in this release.

## 1. Prerequisites

- Git checkout of this repository.
- Python 3.10 or newer for the control process and demos.
- Python 3.10 or newer for the worker virtual environment (verified with 3.12.10).
- Free disk space: about 1.7 GB for the GGML f16 model plus small space for the runtime and worker environment.
- Windows demos: the four LingoFuse native DLLs copied into `deploy/` (not committed). Run `powershell -ExecutionPolicy Bypass -File scripts\fetch_runtime.ps1 -Source "<lingofuse>\Binary"`.
- Pascal CLI build: FPC 3.2.2 or newer, a directory containing `Z.Core.pas`, and the LingoFuse Pascal bindings (`lingofuse_import.pas`, `lingofuse_helper.pas`).
- Runtime build: a C++17 toolchain and CMake to build `whisper.cpp` (not needed if a matching prebuilt CPU runtime is already prepared).

## 2. Build the whisper.cpp runtime

From a checkout of https://github.com/ggml-org/whisper.cpp at commit `45acbbae461c975622bdb6093176b6ddabd1b9ff`:

```powershell
git checkout 45acbbae461c975622bdb6093176b6ddabd1b9ff
cmake -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release --target whisper-cli
```

Copy the resulting `whisper-cli.exe`, `whisper.dll`, `ggml.dll`, `ggml-base.dll`, and `ggml-cpu.dll` into `<data-root>/runtime/whispercpp/`. Verify with `whisper-cli.exe --version`; the validation build prints `whisper.cpp version: 1.9.6-dev`. Do not distribute these binaries from this repository.

## 3. Data root layout

Set `ASR_LAB_ROOT` to a data root outside Git:

- `<data-root>/envs/whispercpp/`: worker virtual environment.
- `<data-root>/models/whisper-large-v3-turbo-ggml/ggml-model.bin`: GGML f16 model file.
- `<data-root>/runtime/whispercpp/`: whisper.cpp binaries and DLLs.
- `<data-root>/out/`: service scratch output and WebUI uploads.

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
python scripts\download_models.py
python scripts\download_models.py --check --hash
```

## 4. Worker environment

```powershell
python -m venv "$env:ASR_LAB_ROOT\envs\whispercpp"
& "$env:ASR_LAB_ROOT\envs\whispercpp\Scripts\python.exe" -m pip install --upgrade pip
& "$env:ASR_LAB_ROOT\envs\whispercpp\Scripts\python.exe" -m pip install -r requirements\model.txt
python -m pip install -r requirements\service.txt
```

The control Python needs `requirements/service.txt` for the HTTP Bridge (Flask), optional ModelScope SDK, and `requests`. The worker venv has no required packages because whisper.cpp decodes audio and runs inference. `pip install -r requirements\model.txt` is a no-op with explanatory comments only.

## 5. Run the service self-test

```powershell
python -X utf8 asr_lf_service.py --selftest --audio samples\zh.mp3 --language zh
```

Expected: `"ok": true`, `text` equal to `开放时间早上九点至下午五点`, `language: zh`, `confidence` 0.9307, `device: cpu`, `compute_type: f16`, `duration_s` 5.622, `elapsed_s` about 10.1 seconds, `rtf` about 1.80. The helper `scripts\run_selftest.ps1 -LabRoot $env:ASR_LAB_ROOT -Audio samples\zh.mp3 -Language zh` wraps the same command.

## 6. Start and stop the resident service

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1 -LabRoot $env:ASR_LAB_ROOT
powershell -ExecutionPolicy Bypass -File scripts\start_service.ps1 -Stop
```

The service exposes LingoFuse App `ASR` on `ipc:asr`, checks `deploy\LingoFuse64.dll`, and chooses the control Python from `ASR_SERVICE_PYTHON` or `PATH`. The worker is started lazily; each transcription spawns `whisper-cli.exe`. Worker startup timeout is 120 seconds and per-call timeout is 300 seconds in `config/service.json`.

## 7. Start the HTTP Bridge and WebUI

```powershell
powershell -ExecutionPolicy Bypass -File demos\web\_1701_ZASR_WhisperCPP_WebUI\start_web_demo.ps1 -LabRoot $env:ASR_LAB_ROOT
```

Or start components manually:

```powershell
python -X utf8 vendor\lingofuse\bridge.py --endpoint ipc:asr --app ASR --port 8082 --timeout 300000 --no-precheck
python -X utf8 demos\web\_1701_ZASR_WhisperCPP_WebUI\serve_web_demo.py --port 8092 --bridge http://127.0.0.1:8082
```

Open `http://127.0.0.1:8092/` locally; `/?demo=zh` loads and transcribes the bundled Chinese sample. The stop switch is `start_web_demo.ps1 -Stop`.

## 8. Compile the Pascal CLI demo

```powershell
$env:FPC = "<path-to-fpc.exe>"
$env:Z_CORE_DIR = "<path-to-folder-containing-Z.Core.pas>"
$env:LINGOFUSE_PASCAL_DIR = "<path-to-folder-containing-lingofuse_import.pas>"
powershell -ExecutionPolicy Bypass -File scripts\build_pascal_demo.ps1
```

Or pass the paths explicitly:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_pascal_demo.ps1 `
  -Fpc "<path-to-fpc.exe>" -ZCoreDir "<path-to-Z.Core.pas-folder>" -LingoFusePascalDir "<path-to-lingofuse-import-folder>"
```

Output is `demos\pascal\Binary\_1700_ZASR_WhisperCPP_CLI.exe`; the four runtime DLLs from `deploy\` are copied beside it. The release build with FPC 3.2.2 on Windows x64 compiled 162,849 lines with 7 warnings and 0 errors and produced an 836,608-byte executable. Build products and DCUs are ignored by Git.

Run the self-test:

```powershell
$env:ASR_LF_ROOT = (Get-Location).Path
$env:ASR_LAB_ROOT = "<path-to-data-root>"
$env:ASR_SERVICE_PYTHON = "<path-to-control-python>"
.\demos\pascal\Binary\_1700_ZASR_WhisperCPP_CLI.exe --auto
```

Expected final line: `RESULT: 10/10 PASS` with exit code 0. Evidence is written into `demos\pascal\Binary\_1700_ZASR_WhisperCPP_CLI_result.json` and `_1700_ZASR_WhisperCPP_CLI_run.log`.

## 9. Run the file-batch demo

With the bridge on port 8082:

```powershell
python -X utf8 demos\file_batch\_1702_ZASR_WhisperCPP_FileReader\transcribe_files.py --input samples --out-dir out_batch --language zh --model whisper-large-v3-turbo-ggml
```

Expected summary for the bundled sample: `1/1 succeeded | audio 5.62s | inference about 10.5s | wall about 11.3s`.

## 10. Linux / macOS helper commands

```bash
export ASR_LAB_ROOT="$HOME/asr-lab"
python3 scripts/download_models.py
# Create $ASR_LAB_ROOT/envs/whispercpp, build whisper-cli for the platform, and put it plus its shared libraries in $ASR_LAB_ROOT/runtime/whispercpp.
# Copy liblingofuse.so and its dependent libraries into deploy/.
bash scripts/run_selftest.sh --audio samples/zh.mp3 --language zh
bash scripts/start_service.sh
bash demos/web/_1701_ZASR_WhisperCPP_WebUI/start_web_demo.sh
```

Runtime execution on Linux/macOS was not validated in this release; only script syntax and Python portability were checked. See `PLATFORM_COMPATIBILITY.md`.