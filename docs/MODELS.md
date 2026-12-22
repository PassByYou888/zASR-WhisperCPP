# Models

zASR-WhisperCPP contains exactly one speech-recognition backend: Whisper large-v3-turbo in GGML f16 format, served by the `whisper-large-v3-turbo-ggml` model id through the `whisper.cpp` command-line runtime.

## Model identity

- **Model id:** `whisper-large-v3-turbo-ggml`
- **Aliases:** `whispercpp`, `whisper-cpp`, `whisper.cpp`, `whisper-large-v3-turbo`, `large-v3-turbo`, `ggml-large-v3-turbo`, `whispercpp-large-v3-turbo`
- **Language:** multilingual; `auto` plus 100 language codes, including `zh`, `en`, `ja`, `ko`, and `yue`
- **Model family:** OpenAI Whisper large-v3-turbo, converted to GGML f16
- **Inference runtime:** `whisper.cpp` 1.9.6-dev (https://github.com/ggml-org/whisper.cpp), commit `45acbbae461c975622bdb6093176b6ddabd1b9ff`, invoked as `whisper-cli.exe`
- **ModelScope mirror used by this project:** https://www.modelscope.cn/models/PassByYou888/whisper-large-v3-turbo-ggml
- **License:** MIT for whisper.cpp and the Whisper model weights. See `LICENSES/whisper.cpp-MIT.txt` and `LICENSES/whisper-large-v3-turbo-MIT.txt`.

## Runtime file

The downloader manifest has one file in `<data-root>/models/whisper-large-v3-turbo-ggml/`.

- `ggml-model.bin`: 1,624,555,275 bytes; SHA-256 `1fc70f774d38eb169993ac391eea357ef47c88757ef72ee5943879b7e8e2bc69`

The file is the GGML f16 conversion of `ggml-large-v3-turbo.bin` and is referenced directly by `config/service.json` as both the required file and `model_file`. Weights are never committed to Git.

The separate runtime directory `<data-root>/runtime/whispercpp/` holds the whisper.cpp binaries built from the upstream source:

- `whisper-cli.exe`: 489,472 bytes
- `whisper.dll`: 486,400 bytes
- `ggml.dll`: 60,928 bytes
- `ggml-base.dll`: 716,800 bytes
- `ggml-cpu.dll`: 1,046,016 bytes

Those sizes are from the validated Windows x64 Release build and are informational; the service checks that `whisper-cli.exe` exists and can report its version.

## Downloading and verifying

The standalone downloader is `scripts/download_models.py`; the repository root also has a beginner-friendly wrapper with the same options.

```powershell
$env:ASR_LAB_ROOT = "<path-to-data-root>"
python scripts\download_models.py
python scripts\download_models.py --check --hash
python scripts\download_models.py --target "<model-dir>" --check --hash
```

Behavior:

- Default target is `<ASR_LAB_ROOT>/models/whisper-large-v3-turbo-ggml` (or the repository `data/models/...` directory when `ASR_LAB_ROOT` is unset).
- The default source is ModelScope repository `PassByYou888/whisper-large-v3-turbo-ggml`. The downloader tries the ModelScope SDK (`modelscope`) when it is installed and falls back to standard-library HTTPS; `--source https` forces the HTTPS path.
- Downloads are written through a `.part` temporary file and resumed when possible; the file is moved into place only after the expected byte count is reached. Complete files are skipped on reruns.
- `--check` without `--hash` validates the exact file size only; `--check --hash` validates exact size and SHA-256.
- A successful verification prints `"ok": true`, `"hash_checked": true`, `"total_bytes": 1624555275`, one file entry with `"ok": true`, and empty `"missing"` and `"bad"` arrays. The sanitized output from the release run is archived at `source-data/demo/model_check_20261223.json`.

## Using another local model path

The backend contract expects the filename `ggml-model.bin` in `<ASR_LAB_ROOT>/models/whisper-large-v3-turbo-ggml/` and `whisper-cli.exe` in `<ASR_LAB_ROOT>/runtime/whispercpp/`. To keep the same GGML weights at another path, point `ASR_LAB_ROOT` to a data root that preserves that folder layout. Other model sizes or quantizations are not part of this single-model release; the service reports `compute_type` from the `ftype` field in whisper-cli JSON, which is `f16` for the bundled model.

## Licensing and redistribution

The Whisper model is distributed by OpenAI under the MIT License; the GGML conversion is covered by the same MIT terms as stated in `LICENSES/whisper-large-v3-turbo-MIT.txt`. The ModelScope mirror in this project is provided for convenient downloading. Review the upstream model card and included license copies before redistributing weights. This repository does not commit or redistribute model weights.