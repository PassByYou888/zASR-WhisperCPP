# Platform Compatibility

This page records what was actually built and run for zASR-WhisperCPP in the 2026-12-23 release, and what remains unverified. Measurements come from local real runs on CPU; machine names, specific CPU models, and absolute paths are intentionally omitted.

## Verified in this release

- **Operating system:** Windows x64 (Windows 11 class host).
- **Control process:** Python 3.14.7, standard library plus vendored LingoFuse Python binding; Flask 3.1.3, requests 2.34.2, and modelscope 1.40.3 installed for the bridge and downloader.
- **Worker environment:** Python 3.12.10 with no required third-party packages; inference is executed by `whisper-cli.exe` from whisper.cpp 1.9.6-dev (commit `45acbbae461c975622bdb6093176b6ddabd1b9ff`) built with CMake and Visual Studio 2022 for Windows x64; CPU only, 16 threads, beam size 5, `device=cpu`, `compute_type=f16`.
- **Model:** Whisper large-v3-turbo GGML f16, one file `ggml-model.bin`, 1,624,555,275 bytes, exact size and SHA-256 verified with `scripts/download_models.py --check --hash`.
- **LingoFuse service:** App `ASR` on `ipc:asr`; eight APIs (`asr.info`, `asr.health`, `asr.list_models`, `asr.list_languages`, `asr.transcribe`, `asr.ping`, `asr.bye`, `asr.shutdown`); resident service start/stop verified. `asr.list_languages` reports 101 accepted values (`auto` plus 100 codes).
- **Pascal CLI demo (1700):** compiled with FPC 3.2.2 on Windows x64: 162,849 lines compiled, 7 warnings, 0 errors, executable 836,608 bytes; `--auto` completed 10/10 checks and exit code 0 with `samples/zh.mp3` on CPU (9.75 seconds, RTF 1.734, `lang=zh`).
- **WebUI demo (1701):** served by Python standard-library proxy on port 8092 through the LingoFuse HTTP Bridge on 127.0.0.1:8082; desktop 1440x900 and mobile 500x1525 browser screenshots captured from a real run of the Chinese sample (10.5 seconds processing, RTF 1.876, mean token confidence 93.1%).
- **File-batch demo (1702):** 1/1 succeeded for `samples/zh.mp3`; 5.62 seconds audio, 10.52 seconds inference, RTF 1.871, wall 11.30 seconds.
- **Python compile checks:** `asr_lf_service.py`, worker modules, downloader, WebUI server, and batch script compile with `python -m py_compile`.

## Compatible by design but not runtime-verified here

- **Delphi compiler compatibility:** the Pascal client and CLI source use Delphi-compatible Object Pascal and FPC-specific branches are guarded, but Delphi IDE/compiler execution was not run in this release.
- **Linux and macOS runtime:** shell helpers (`scripts/start_service.sh`, `scripts/run_selftest.sh`, `demos/web/_1701_ZASR_WhisperCPP_WebUI/start_web_demo.sh`, `start_web_demo.ps1` sibling) are provided and checked for shell syntax, and the Python code is portable, but no Linux/macOS machine was used for a real service, whisper-cli runtime build, Pascal build, or screenshot run. Do not claim Linux/macOS runtime validation from this release.
- **GPU:** not supported; only the CPU runtime was built and verified. All results are CPU f16 only.
- **Audio formats:** WAV, MP3, FLAC, and OGG are decoded by whisper.cpp's miniaudio backend. M4A, AAC, WMA, and WebM pass the extension check but may fail at inference time.
- **Long audio and streaming:** whisper.cpp processes whole files with chunking and beam search; very long files and live microphone streaming were not benchmarked. Interactive demos use the short bundled Chinese clip.
- **Per-word timings:** not exposed. The worker aggregates token probabilities into mean confidence and returns segment start/end times only.
- **Performance shape:** each transcription starts a fresh whisper-cli process and reloads the 1.6 GB model. RTF above 1 on the validation CPU is expected for short clips; no resident model cache is implemented.

## Numeric summary of validated runs

- Model size: 1,624,555,275 bytes in one file.
- Selftest: 5.622 seconds audio, 10.141 seconds elapsed, RTF 1.8039, confidence 0.9307.
- Pascal CLI: 10/10 PASS, 9.747 seconds elapsed (reported as 9.75 s), RTF 1.734, exit code 0.
- WebUI desktop/mobile: 10.5 seconds processing, RTF 1.876, mean token confidence 93.1%.
- Batch: 1/1 OK, 5.62 seconds audio, 10.52 seconds inference, RTF 1.871, wall 11.30 seconds.

## Boundary statement

If a feature or platform is not listed under "Verified in this release", treat it as unverified rather than supported. The repository ships honest evidence for the tested Windows CPU path and documents gaps explicitly.