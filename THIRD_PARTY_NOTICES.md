# Third-Party Notices

zASR-WhisperCPP original code and documentation are released under the Apache License 2.0 (see `LICENSE`). The project uses or references the following third-party components. Third-party components remain under their own licenses.

## Vendored source

### LingoFuse Python binding, HTTP Bridge, and Pascal binding helpers

- Location: `vendor/lingofuse/`, `clients/pascal/lingofuse_import.pas`, `clients/pascal/lingofuse_helper.pas`, `clients/pascal/ASR.ShellRunner.pas` (derived from the LingoFuse shell runner)
- Copyright: LingoFuse authors
- License: MIT
- Upstream: https://github.com/PassByYou888/LingoFuse
- License copy: `LICENSES/lingofuse-MIT.txt`
- Notes: `ASR.ShellRunner.pas` is a local modified copy of `Z.ShellRunner.pas` with an FPC UTF-8 to UTF-16 command-line fix.

No speech-inference source code is vendored in this repository.

## Model and inference runtime

### whisper.cpp runtime

- Runtime: `whisper.cpp` 1.9.6-dev (commit `45acbbae461c975622bdb6093176b6ddabd1b9ff`)
- Upstream project: https://github.com/ggml-org/whisper.cpp
- License: MIT
- License copy: `LICENSES/whisper.cpp-MIT.txt`
- Notes: Built separately by the user or by following `docs/BUILD_AND_RUN.md`; `whisper-cli.exe` and its DLLs are placed under `<data-root>/runtime/whispercpp/` and are not redistributed in this repository. The build bundles ggml, miniaudio, and other upstream components under their respective licenses.

### Whisper large-v3-turbo GGML f16 model

- Model id: `whisper-large-v3-turbo-ggml`
- Upstream model: OpenAI Whisper large-v3-turbo, https://github.com/openai/whisper
- Default download mirror: https://www.modelscope.cn/models/PassByYou888/whisper-large-v3-turbo-ggml
- License: MIT
- License copy: `LICENSES/whisper-large-v3-turbo-MIT.txt`
- Notes: Model weights are not redistributed in this repository. `scripts/download_models.py` downloads the single GGML f16 file `ggml-model.bin` (1,624,555,275 bytes) from ModelScope.

## Runtime dependencies installed separately

The worker environment has no required PyPI packages. Control-side and optional packages are not redistributed in this repository:

- `flask`, BSD-3-Clause, https://github.com/pallets/flask (HTTP Bridge only)
- `requests`, Apache-2.0, https://github.com/psf/requests (optional downloader helper)
- `modelscope`, Apache-2.0, https://github.com/modelscope/modelscope (optional downloader SDK)
- `soundfile`, BSD-3-Clause, https://github.com/bastibe/python-soundfile (optional duration metadata only)
- Python standard library, PSF License

## LingoFuse native runtime

- Location: `deploy/` (not committed to Git; fetched with `scripts/fetch_runtime.ps1`)
- Files: `LingoFuse64.dll`, `z_ipc_64.dll`, `mimalloc64.dll`, `mimalloc-redirect.dll`
- License: MIT (LingoFuse)
- Notes: Native runtime required by the resident service and Pascal demo.

## Data and samples

- `samples/zh.mp3`: short Mandarin speech sample used by the built-in demos.
- Batch evidence in `source-data/demo/` records local test runs on that sample. Absolute paths and machine-specific details were removed before committing.

## Trademarks

All product names, model names, and project names are the property of their respective owners. They are used only for identification and attribution.